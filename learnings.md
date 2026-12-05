## Day 1
- Model names change. A 404 from the API means the model name is wrong (claude-sonnet-4-0 is gone; using claude-haiku-5-5).
- Windows blocked pip.exe; "python -m pip" works around it. Also made synthetic meeting audio with 3 TTS voices so I have a test file with a known answer key.

## Day 2
- AssemblyAI sync API is fast but has no speaker labels; switched to the async API (SDK waits for the result).
- Diarization only gives Speaker A/B/C. Audio path got 30 turns vs 31 real ones: a short line from a similar voice was merged.
- Most meeting tools already export transcripts (.vtt) with real names, so the app reads those first; audio is the fallback.

## Day 3
- Structured output: Pydantic schema -> tool input_schema, tool_choice forces Claude to call it, Pydantic validates, retry with the error if invalid.
- Eval vs answer key: 5/5 tickets on both audio and Teams paths, 0 extra, 0 wrong owners.
- Claude left Speaker A unnamed instead of guessing (Priya is never named in the meeting). FAQ ticket got no priority because "no rush" was not treated as a stated priority.
- Restructured into a package: schemas/, sources/, llm/, pipeline.py, plus 17 offline tests with a fake client.