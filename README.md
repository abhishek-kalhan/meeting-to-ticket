# Meeting-to-Ticket

Turn a meeting recording or transcript into clean, reviewed tickets, ready for Jira.

> Work in progress. Jira integration and the Streamlit review screen are coming next.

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

## Setup

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
copy .env.example .env      # then add your API keys
```

## Usage

```powershell
python main.py samples/meeting1_teams.vtt                 # Teams transcript
python main.py samples/meeting1.mp3 --speakers 3          # audio file
python main.py samples/meeting1_audio_transcript.json     # saved transcript, no AssemblyAI cost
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
  pipeline.py      the full flow, used by the CLI and (soon) the UI
scripts/           helper scripts (synthetic test audio)
samples/           synthetic test meeting: script + answer key, audio, Teams .vtt
tests/
```

## Test data

`samples/` holds a synthetic meeting (no real people or companies): a script with an answer key of 5 expected tickets, three-voice audio generated with `scripts/make_sample_audio.py`, and a Teams-style `.vtt` of the same meeting.
