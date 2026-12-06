"""Streamlit review screen: pick a meeting, review and edit the tickets, then create them in Jira.

Run from the project folder:
    python -m streamlit run app.py

Nothing reaches Jira until a person has reviewed the tickets and pressed the button.
The look (colours, fonts, the meeting ribbon, button animations) lives in ui/ and .streamlit/config.toml.
"""

from __future__ import annotations

import os
import tempfile
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

from meeting_to_ticket.integrations.jira import create_tickets, find_account_id
from meeting_to_ticket.integrations.team import TeamMember, find_member, load_team, save_team, team_file
from meeting_to_ticket.llm import apply_names, extract_tickets
from meeting_to_ticket.pipeline import PipelineResult, run_pipeline
from meeting_to_ticket.schemas.transcript import GENERIC_SPEAKER
from meeting_to_ticket.schemas import Priority, SpeakerGuess, SpeakerMap, Ticket, TicketList, TranscriptSource
from meeting_to_ticket.sources import AUDIO_EXTENSIONS, load_transcript
from ui.palette import PLUM
from ui.theme import apply_theme, step_heading
from ui.waveform import readout_html, speaker_colours, waveform_html

SAMPLES = {
    "Teams transcript (.vtt)": Path("samples/meeting1_teams.vtt"),
    "Saved audio transcript (.json)": Path("samples/meeting1_audio_transcript.json"),
    "Audio recording (.mp3, uses AssemblyAI)": Path("samples/meeting1.mp3"),
    "Release check-in, Teams (.vtt)": Path("samples/meeting2_teams.vtt"),
    "Release check-in, unnamed speakers (.json)": Path("samples/meeting2_unnamed_speakers.json"),
}
UPLOAD_TYPES = ["vtt", "json", *sorted(ext.lstrip(".") for ext in AUDIO_EXTENSIONS)]
PRIORITY_OPTIONS = [p.value for p in Priority]
JIRA_VARS = ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "JIRA_PROJECT_KEY")
SOURCE_LABELS = {
    TranscriptSource.VTT: "Transcript from the meeting tool",
    TranscriptSource.AUDIO: "Transcribed from a recording",
    TranscriptSource.JSON: "Saved transcript",
}

st.set_page_config(page_title="Meeting-to-Ticket", page_icon=":material/graphic_eq:", layout="wide")
apply_theme()


# ---------- state ----------

def _init_state() -> None:
    defaults = {
        "result": None,          # PipelineResult of the current meeting
        "source_name": None,     # file name shown in the header
        "run_id": 0,             # bumps on every new extraction, resets the editor
        "jira_results": None,    # list of (Ticket, key) after pressing Create
        "created_run_id": None,  # run_id that was already sent to Jira for real
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def _set_result(result: PipelineResult, source_name: str) -> None:
    st.session_state.result = result
    st.session_state.source_name = source_name
    st.session_state.run_id += 1
    st.session_state.jira_results = None


# ---------- ticket table <-> Ticket objects ----------

def _tickets_to_df(tickets: list[Ticket]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "#": i,  # matches the numbered markers on the waveform
                "Create": True,
                "Title": t.title,
                "Assignee": t.assignee or "",
                "Due": t.due or "",
                "Priority": t.priority.value if t.priority else None,
                "Description": t.description,
                "Source quote": t.source_quote,
            }
            for i, t in enumerate(tickets, start=1)
        ],
        columns=["#", "Create", "Title", "Assignee", "Due", "Priority", "Description", "Source quote"],
    )


def _clean(value) -> str | None:
    """Empty cells come back as None, NaN or ''; turn them all into None."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    return text or None


def _df_to_tickets(df: pd.DataFrame) -> list[Ticket]:
    tickets = []
    for row in df.to_dict("records"):
        title = _clean(row.get("Title"))
        if not row.get("Create") or not title:
            continue
        tickets.append(Ticket(
            title=title,
            description=_clean(row.get("Description")) or "",
            assignee=_clean(row.get("Assignee")),
            due=_clean(row.get("Due")),
            priority=_clean(row.get("Priority")),
            source_quote=_clean(row.get("Source quote")) or "",
        ))
    return tickets


# ---------- actions ----------

def _process(path: Path, display_name: str, speakers: int | None) -> bool:
    """Run the pipeline. Returns True on success; on failure shows the error and returns False."""
    with st.spinner(f"Processing {display_name}..."):
        try:
            result = run_pipeline(path, speakers_expected=speakers)
        except Exception as err:  # show any failure on screen instead of a crash
            st.error(f"Could not process {display_name}: {err}")
            return False
    _set_result(result, display_name)
    return True


def _process_upload(upload, speakers: int | None) -> bool:
    suffix = Path(upload.name).suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(upload.getbuffer())
        tmp_path = Path(tmp.name)
    try:
        return _process(tmp_path, upload.name, speakers)
    finally:
        tmp_path.unlink(missing_ok=True)


def _reextract_with_names(names: dict[str, str]) -> None:
    result: PipelineResult = st.session_state.result
    old = {g.label: g for g in result.speaker_map.speakers}
    new_map = SpeakerMap(speakers=[
        SpeakerGuess(label=label, name=names[label].strip() or None, evidence=old[label].evidence)
        for label in old
    ])
    named = apply_names(result.transcript, new_map)
    with st.spinner("Re-extracting tickets with the corrected names..."):
        try:
            tickets = extract_tickets(named)
        except Exception as err:
            st.error(f"Could not re-extract tickets: {err}")
            return
    _set_result(
        PipelineResult(transcript=result.transcript, named_transcript=named, speaker_map=new_map, tickets=tickets),
        st.session_state.source_name,
    )


# ---------- sidebar: choose a meeting ----------

def _sidebar() -> None:
    with st.sidebar:
        st.header("Choose a meeting")
        mode = st.radio("Input", ["Use the sample meeting", "Upload a file"], label_visibility="collapsed")

        upload = sample_path = None
        if mode == "Use the sample meeting":
            sample_label = st.selectbox("Sample", list(SAMPLES))
            sample_path = SAMPLES[sample_label]
            is_audio = sample_path.suffix in AUDIO_EXTENSIONS
        else:
            upload = st.file_uploader("Transcript or recording", type=UPLOAD_TYPES)
            is_audio = bool(upload) and Path(upload.name).suffix.lower() in AUDIO_EXTENSIONS

        speakers = None
        if is_audio:
            count = st.number_input("Number of speakers (0 = auto)", min_value=0, max_value=20, value=0)
            speakers = int(count) or None
            st.caption("Audio is transcribed by AssemblyAI, which is a paid call.")

        ready = sample_path is not None or upload is not None
        if st.button("Process meeting", type="primary", disabled=not ready, width="stretch"):
            if upload is not None:
                _process_upload(upload, speakers)
            else:
                _process(sample_path, sample_path.name, speakers)

        st.divider()
        st.caption(
            "Transcripts from Teams or Zoom (.vtt) already have real names. "
            "Recordings are transcribed first, then Claude works out who is who."
        )


# ---------- main area ----------

def _top_bar(right: str = "") -> None:
    st.markdown(
        f'<div class="m2t-top"><span class="m2t-mark">Meeting-to-Ticket</span>'
        f'<span class="m2t-file">{escape(right)}</span></div>',
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def _idle_waveform() -> str:
    """The sample meeting drawn without markers, for the empty state. Local parse only, no API calls."""
    try:
        return waveform_html(load_transcript(SAMPLES["Teams transcript (.vtt)"]))
    except Exception:
        return ""


def _intro() -> None:
    _top_bar()
    st.markdown(
        '<div class="m2t-hero"><h1>Turn a meeting into reviewed Jira tickets.</h1>'
        "<p>Every meeting leaves a trail of promises. This finds each one, shows you the line it came from, "
        "and creates a ticket only after you approve it.</p></div>",
        unsafe_allow_html=True,
    )
    _drop_zone()
    st.markdown(_idle_waveform(), unsafe_allow_html=True)
    st.markdown(
        '<div class="m2t-chain">'
        '<div class="m2t-node"><b></b><strong>Transcript</strong>'
        "<span>Use the meeting tool's transcript, or transcribe a recording.</span></div>"
        '<div class="m2t-node"><b></b><strong>Speakers</strong>'
        "<span>Claude names unknown voices from clues in the talk, and never guesses.</span></div>"
        '<div class="m2t-node"><b></b><strong>Review</strong>'
        "<span>Edit, add or drop tickets. Each one keeps its source quote.</span></div>"
        '<div class="m2t-node"><b></b><strong>Jira</strong>'
        "<span>Only the tickets you approve are created.</span></div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _drop_zone() -> None:
    """Big drag-and-drop area on the start screen. The sidebar keeps the samples and a smaller uploader."""
    upload = st.file_uploader(
        "Drop a meeting transcript (.vtt from Teams or Zoom, or a saved .json) or an audio recording",
        type=UPLOAD_TYPES, key="drop_upload",
    )
    if upload is None:
        st.markdown('<p class="m2t-or">No file handy? Try the sample meeting from the sidebar.</p>',
                    unsafe_allow_html=True)
        return
    speakers = None
    if Path(upload.name).suffix.lower() in AUDIO_EXTENSIONS:
        count = st.number_input("Number of speakers (0 = auto)", min_value=0, max_value=20, value=0,
                                key="drop_speakers")
        speakers = int(count) or None
        st.caption("Audio is transcribed by AssemblyAI, which is a paid call.")
    if st.button(f"Process {upload.name}", type="primary", key="drop_process"):
        if _process_upload(upload, speakers):
            st.rerun()  # the review screen replaces this one


def _duration(result: PipelineResult) -> str | None:
    turns = result.transcript.turns
    if not turns or turns[-1].end_ms is None or turns[0].start_ms is None:
        return None
    seconds = max(turns[-1].end_ms - turns[0].start_ms, 0) // 1000
    return f"{seconds // 60}:{seconds % 60:02d}"


def _summary(result: PipelineResult) -> None:
    _top_bar(f"{st.session_state.source_name}, {SOURCE_LABELS[result.transcript.source].lower()}")
    st.markdown(waveform_html(result.named_transcript, result.tickets.tickets), unsafe_allow_html=True)

    readings = [
        (str(len(result.transcript.turns)), "turns"),
        (str(len(result.transcript.speakers)), "speakers"),
        (str(len(result.tickets.tickets)), "tickets found"),
    ]
    if duration := _duration(result):
        readings.insert(0, (duration, "minutes"))
    st.markdown(readout_html(readings), unsafe_allow_html=True)

    with st.expander("Read the transcript"):
        for turn in result.named_transcript.turns:
            st.markdown(f"**{turn.speaker}:** {turn.text}")


def _speakers_section(result: PipelineResult, step: int) -> None:
    step_heading(step, "Check the speaker names",
                 "Claude's guesses from the conversation. Fix or fill in any name, then re-extract.")
    colours = speaker_colours(result.named_transcript)  # same colours as the waveform
    with st.form("speaker_names", border=False):
        names = {}
        for guess in result.speaker_map.speakers:
            col_label, col_name, col_why = st.columns([1.1, 2, 4])
            col_label.markdown(
                f'<div class="m2t-who"><i style="background:{colours.get(guess.name or guess.label, PLUM)}"></i>'
                f"{escape(guess.label)}</div>",
                unsafe_allow_html=True,
            )
            names[guess.label] = col_name.text_input(
                "Name", value=guess.name or "", placeholder="Unknown, type a name", key=f"name_{guess.label}",
                label_visibility="collapsed",
            )
            why = escape(guess.evidence) if guess.name else f"Needs a name. {escape(guess.evidence)}"
            col_why.markdown(
                f'<div class="m2t-why{"" if guess.name else " needs"}">{why}</div>', unsafe_allow_html=True
            )
        changed = any((names[g.label].strip() or None) != g.name for g in result.speaker_map.speakers)
        if st.form_submit_button("Apply names and re-extract tickets"):
            if changed:
                _reextract_with_names(names)
                st.rerun()
            else:
                st.info("No names changed.")


def _tickets_section(result: PipelineResult, step: int) -> list[Ticket]:
    step_heading(step, "Review the tickets",
                 "The numbers match the markers on the waveform. Edit any cell, untick Create to skip a ticket, "
                 "or add a row at the bottom.")
    edited = st.data_editor(
        _tickets_to_df(result.tickets.tickets),
        key=f"tickets_{st.session_state.run_id}",
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        column_config={
            "#": st.column_config.NumberColumn(width=40, disabled=True, help="Marker on the waveform"),
            "Create": st.column_config.CheckboxColumn(width="small", default=True),
            "Title": st.column_config.TextColumn(required=True, width="large"),
            "Assignee": st.column_config.TextColumn(width="small"),
            "Due": st.column_config.TextColumn(width="small"),
            "Priority": st.column_config.SelectboxColumn(options=PRIORITY_OPTIONS, width="small"),
            "Description": st.column_config.TextColumn(width="large"),
            "Source quote": st.column_config.TextColumn(width="large", disabled=True,
                                                        help="The line in the meeting this ticket came from"),
        },
    )
    try:
        approved = _df_to_tickets(edited)
    except ValueError as err:
        st.error(f"One of the edited tickets is not valid: {err}")
        return []

    st.download_button(
        "Download approved tickets (JSON)",
        data=TicketList(tickets=approved).model_dump_json(indent=2),
        file_name=f"{Path(st.session_state.source_name).stem}_tickets.json",
        mime="application/json",
    )
    return approved


def _plural(n: int) -> str:
    return f"{n} ticket{'s' if n != 1 else ''}"


def _results_html(results: list[tuple[Ticket, str]]) -> str:
    """Rows for tickets that were sent to Jira: a link to each new issue, or the error."""
    base_url = (os.getenv("JIRA_BASE_URL") or "").rstrip("/")
    rows = []
    for ticket, key in results:
        title = escape(ticket.title)
        delay = f' style="animation-delay:{len(rows) * 70}ms"'  # rows settle in one after another
        if str(key).startswith("FAILED"):
            rows.append(
                f'<div class="m2t-row fail"{delay}><span class="k">Failed</span>'
                f'<span>{title}<br><span class="e">{escape(str(key))}</span></span></div>'
            )
        else:
            link = f'<a href="{escape(base_url)}/browse/{escape(key)}" target="_blank">{escape(key)}</a>'
            rows.append(f'<div class="m2t-row ok"{delay}><span class="k">{link}</span><span>{title}</span></div>')
    return f'<div class="m2t-results">{"".join(rows)}</div>'


def _jira_ready() -> bool:
    return all(os.getenv(name) for name in JIRA_VARS)


@st.cache_data(ttl=600, show_spinner=False)
def _account_id(email: str) -> str | None:
    """Cached so reopening the preview doesn't ask Jira again for the same email."""
    return find_account_id(email)


def _assignee_chip(ticket: Ticket, team: list[TeamMember]) -> tuple[str, str]:
    """Text and style for the Assignee chip: who the ticket will really be assigned to in Jira."""
    if not ticket.assignee:
        return "Unassigned", "empty"
    member = find_member(team, ticket.assignee)
    if member is None:
        return f"{ticket.assignee}, not in the team list (stays unassigned)", "warn"
    if not member.email:
        return f"{member.name}, no email yet (stays unassigned)", "warn"
    if not _jira_ready():
        return f"{member.name} ({member.email})", ""
    try:
        found = _account_id(member.email)
    except Exception:
        return f"{member.name}, couldn't check Jira (will try when creating)", "warn"
    if found is None:
        return f"{member.name}, {member.email} not found in Jira (stays unassigned)", "warn"
    return f"{member.name} ({member.email})", "ok"


def _preview_html(tickets: list[Ticket], team: list[TeamMember]) -> str:
    """One card per ticket, laid out roughly the way it will look in Jira."""
    cards = []
    for n, t in enumerate(tickets, start=1):
        meta = [
            ("Assignee", *_assignee_chip(t, team)),
            ("Due", t.due or "No date", "" if t.due else "empty"),
            ("Priority", t.priority.value if t.priority else "Not set", "" if t.priority else "empty"),
        ]
        chips = "".join(
            f'<span class="m2t-chip {style}"><em>{label}</em>{escape(v)}</span>' for label, v, style in meta
        )
        quote = f'<p class="m2t-pv-quote">"{escape(t.source_quote)}"</p>' if t.source_quote else ""
        cards.append(
            f'<div class="m2t-pv" style="animation-delay:{(n - 1) * 60}ms">'
            f'<span class="m2t-pv-n">{n}</span><div class="m2t-pv-body">'
            f'<h4>{escape(t.title)}</h4><div class="m2t-chips">{chips}</div>'
            f'<p class="m2t-pv-desc">{escape(t.description)}</p>{quote}</div></div>'
        )
    return f'<div class="m2t-pv-list">{"".join(cards)}</div>'


@st.dialog("Preview tickets", width="large")
def _preview_dialog(approved: list[Ticket]) -> None:
    st.markdown(
        f'<p class="m2t-hint">These {_plural(len(approved))} will be created in Jira exactly as shown. '
        "Close this window to keep editing.</p>",
        unsafe_allow_html=True,
    )
    team = load_team()
    with st.spinner("Matching assignees in Jira..."):
        st.markdown(_preview_html(approved, team), unsafe_allow_html=True)

    missing = [name for name in JIRA_VARS if not os.getenv(name)]
    already_created = st.session_state.created_run_id == st.session_state.run_id
    if missing:
        st.warning(f"Jira is not set up yet. Add these to .env, then restart the app: {', '.join(missing)}.")
    elif already_created:
        st.info("These tickets are already in Jira. Process the meeting again to start over.")

    if st.button(f"Create {_plural(len(approved))} in Jira", type="primary", width="stretch",
                 disabled=bool(missing) or already_created, key="dialog_create"):
        with st.spinner("Creating tickets in Jira..."):
            st.session_state.jira_results = create_tickets(approved, team=team)
        st.session_state.created_run_id = st.session_state.run_id
        st.rerun()  # closes the pop-up; the results show on the page


def _names_from_meeting(result: PipelineResult, approved: list[Ticket]) -> list[str]:
    """Real names that came up in this meeting: assignees first, then named speakers."""
    names = [t.assignee for t in approved if t.assignee]
    names += [s for s in result.named_transcript.speakers if not GENERIC_SPEAKER.fullmatch(s)]
    return list(dict.fromkeys(n.strip() for n in names if n and n.strip()))


def _team_section(result: PipelineResult, approved: list[Ticket]) -> None:
    """Edit team.json from the page: who each name is, and the email they use in Jira."""
    team = load_team()
    missing = [n for n in _names_from_meeting(result, approved) if find_member(team, n) is None]
    rows = [{"Name": m.name, "Also called": ", ".join(m.aliases), "Email": m.email or ""} for m in team]
    rows += [{"Name": n, "Also called": "", "Email": ""} for n in missing]
    label = ((f"Team emails: {len(missing)} names from this meeting need an email" if len(missing) > 1
              else "Team emails: 1 name from this meeting needs an email")
             if missing else f"Team emails: {len(team)} people")
    with st.expander(label, expanded=bool(missing) and not team):
        st.markdown(
            '<p class="m2t-hint">Tickets are assigned by matching the name from the meeting to this list, '
            "then finding that email in Jira. First names work when they are unique. "
            f"Saved to <code>{escape(str(team_file()))}</code>, which stays out of git.</p>",
            unsafe_allow_html=True,
        )
        edited = st.data_editor(
            pd.DataFrame(rows, columns=["Name", "Also called", "Email"]),
            key=f"team_{st.session_state.run_id}",
            num_rows="dynamic",
            hide_index=True,
            width="stretch",
            column_config={
                "Name": st.column_config.TextColumn(required=True, help="Full name, e.g. Rahul Verma"),
                "Also called": st.column_config.TextColumn(help="Other names, separated by commas"),
                "Email": st.column_config.TextColumn(help="The email they log in to Jira with"),
            },
        )
        if st.button("Save team list", key="save_team"):
            new_team = []
            for row in edited.to_dict("records"):
                name = _clean(row.get("Name"))
                if not name:
                    continue
                email = _clean(row.get("Email"))
                if email and "@" not in email:
                    st.error(f"'{email}' for {name} doesn't look like an email address.")
                    return
                aliases = [a.strip() for a in (_clean(row.get("Also called")) or "").split(",") if a.strip()]
                new_team.append(TeamMember(name=name, email=email, aliases=aliases))
            save_team(new_team)
            st.toast(f"Saved {len(new_team)} people to the team list.")
            st.rerun()


def _jira_section(result: PipelineResult, approved: list[Ticket], step: int) -> None:
    step_heading(step, "Create in Jira",
                 "Preview the approved tickets first. Nothing is sent until you press Create in the preview.")
    _team_section(result, approved)
    if st.button(f"Preview {_plural(len(approved))}", type="primary", disabled=not approved):
        _preview_dialog(approved)

    results = st.session_state.jira_results
    if results:
        created = sum(1 for _, key in results if not str(key).startswith("FAILED"))
        st.markdown(f'<p class="m2t-done">Created {created} of {_plural(len(results))} in Jira.</p>',
                    unsafe_allow_html=True)
        st.markdown(_results_html(results), unsafe_allow_html=True)


def main() -> None:
    _init_state()
    _sidebar()
    result: PipelineResult | None = st.session_state.result
    if result is None:
        _intro()
        return
    _summary(result)
    step = 1
    if result.speaker_map:
        _speakers_section(result, step)
        step += 1
    approved = _tickets_section(result, step)
    _jira_section(result, approved, step + 1)


main()
