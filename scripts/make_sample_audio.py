"""
Turn a meeting script into a multi-voice audio file for testing.

Reads lines like:   **PRIYA:** Okay, let's start.
from samples/meeting1_script.md and gives each speaker a different voice,
so the transcription step (speaker labels) has real "people" to separate.

Setup (once):
    python -m pip install edge-tts

Run:
    python scripts/make_sample_audio.py   (run from the project folder)

Output:
    samples/meeting1.mp3
"""

import asyncio
import re
from pathlib import Path

import edge_tts  # free text-to-speech using Microsoft's online neural voices

SCRIPT_FILE = Path("samples/meeting1_script.md")
OUTPUT_FILE = Path("samples/meeting1.mp3")

# One distinct voice per speaker. Different voices = the transcriber can tell them apart.
VOICES = {
    "PRIYA": "en-IN-NeerjaNeural",   # Indian English, female
    "RAHUL": "en-IN-PrabhatNeural",  # Indian English, male
    "NEHA": "en-GB-SoniaNeural",     # British English, female (sounds different from Priya)
}

LINE_PATTERN = re.compile(r"^\*\*([A-Z]+):\*\*\s*(.+)$")   # **NAME:** text
STAGE_DIRECTION = re.compile(r"\*\(.*?\)\*")               # *(laughs)* -> removed


def read_lines(path: Path) -> list[tuple[str, str]]:
    """Return [(speaker, text), ...] from the script, skipping everything else."""
    lines = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        match = LINE_PATTERN.match(raw.strip())
        if not match:
            continue  # headings, answer key, tips, blank lines
        speaker, text = match.groups()
        text = STAGE_DIRECTION.sub("", text).strip()
        if speaker in VOICES and text:
            lines.append((speaker, text))
    return lines


async def make_audio(lines: list[tuple[str, str]], out_path: Path) -> None:
    """Speak each line with its speaker's voice and join everything into one mp3."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as out:
        for i, (speaker, text) in enumerate(lines, start=1):
            print(f"[{i}/{len(lines)}] {speaker}: {text[:50]}")
            speech = edge_tts.Communicate(text, VOICES[speaker])
            async for chunk in speech.stream():
                if chunk["type"] == "audio":
                    out.write(chunk["data"])


def main() -> None:
    lines = read_lines(SCRIPT_FILE)
    if not lines:
        raise SystemExit(f"No speaker lines found in {SCRIPT_FILE}. Check the **NAME:** format.")
    asyncio.run(make_audio(lines, OUTPUT_FILE))
    print(f"\nDone: {OUTPUT_FILE} ({len(lines)} lines)")


if __name__ == "__main__":
    main()