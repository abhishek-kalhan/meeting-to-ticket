# Meeting-to-Ticket

https://github.com/user-attachments/assets/ad3cb214-4d2f-4fcb-9141-6ab9f3d76713

Turn a meeting recording or transcript into clean, reviewed tickets, ready for Jira.

> Work in progress: demo GIF and hosted demo coming next.

## How it works

```
Teams/Zoom transcript (.vtt) ──────────────────────────────┐
                                                           ├─> transcript ─> Claude: who is who? ─> Claude: tickets ─> (Jira)
Audio file (.mp3/.m4a/...) ─> AssemblyAI (speaker labels) ─┘
```

- **Transcript first.** If the meeting tool already made a transcript, the app uses it. Real names, no extra cost.
- **Audio as backup.** AssemblyAI transcribes recordings and labels speakers as A, B, C.
- **Names from context.** Claude works out who "Speaker A" is from clues like "Rahul, where are we?". It leaves a speaker unnamed rather than guessing.
- **Checked output.** Claude must answer through a forced tool call whose input is a Pydantic schema. Invalid output is sent back with the error and retried (up to 3 times).
- **Traceable tickets.** Every ticket keeps the exact quote it came from.
- **Real assignees.** A name from the meeting ("Rahul") is matched to the team list, then to that person's Jira account by email. Unknown or ambiguous names stay unassigned.

## Setup

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
copy .env.example .env      # then add your API keys
```

## Usage

**Review screen (recommended):**

```powershell
python -m streamlit run app.py
```

Pick a sample meeting or drop in a file, check the speaker names, edit the tickets, then preview them and create them in Jira from the preview.

**Assigning tickets to people:** Jira assigns issues by account, not by name. Copy `team.example.json` to `team.json` (or fill in the "Team emails" table in the app) with each person's name and the email they use in Jira. When a ticket's assignee matches someone on the list, the app looks up their Jira account and assigns the issue to them. `team.json` holds real emails, so it is git-ignored.

**Command line:**

```powershell
python main.py samples/meeting1_teams.vtt                 # Teams transcript
python main.py samples/meeting1.mp3 --speakers 3          # audio file
python main.py samples/meeting1_audio_transcript.json     # saved transcript, no AssemblyAI cost
python main.py samples/meeting1_teams.vtt --jira --dry-run  # preview Jira tickets
python main.py samples/meeting1_teams.vtt --jira            # create them in Jira
```

Results are saved to `outputs/`.

## Tests

```powershell
python -m pytest
```

Tests use a fake Claude client, so they run offline and cost nothing.

## Project layout

```
meeting_to_ticket/
  config.py        settings from .env
  schemas/         Pydantic data shapes (Turn, Transcript, Ticket, ...)
  sources/         audio (AssemblyAI) and .vtt readers
  llm/             Claude calls: structured output, speaker names, ticket extraction
  integrations/    Jira (create issues via REST API) and the team list for assignees
  pipeline.py      the full flow, used by the CLI and the UI
app.py             Streamlit review screen
ui/                look of the review screen (colours, the meeting ribbon)
scripts/           helper scripts (synthetic test audio)
samples/           synthetic test meetings with answer keys
tests/
```

## Test data

`samples/` holds a synthetic meeting (no real people or companies): a script with an answer key of 5 expected tickets, three-voice audio generated with `scripts/make_sample_audio.py`, and a Teams-style `.vtt` of the same meeting.
