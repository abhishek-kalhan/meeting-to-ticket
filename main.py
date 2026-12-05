"""Command-line entry point.

Examples:
    python main.py samples/meeting1_teams.vtt
    python main.py samples/meeting1.mp3 --speakers 3
    python main.py samples/meeting1_audio_transcript.json   # reuse a saved transcript, no AssemblyAI cost
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import anthropic

from meeting_to_ticket.config import ConfigError
from meeting_to_ticket.llm import StructuredOutputError
from meeting_to_ticket.pipeline import run_pipeline, save_result
from meeting_to_ticket.sources import TranscriptionError, UnsupportedInputError


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Turn a meeting recording or transcript into tickets.")
    parser.add_argument("input", type=Path, help="Audio file, .vtt transcript, or saved .json transcript")
    parser.add_argument("--speakers", type=int, default=None, help="Number of speakers, if known (audio only)")
    parser.add_argument("--out", type=Path, default=Path("outputs"), help="Folder for results (default: outputs/)")
    parser.add_argument("--no-names", action="store_true", help="Skip working out real names for 'Speaker A' labels")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show debug logs")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    # The HTTP libraries are very chatty at INFO level.
    for noisy in ("httpx", "httpx2", "httpcore", "anthropic", "assemblyai"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    try:
        result = run_pipeline(args.input, speakers_expected=args.speakers, identify_names=not args.no_names)
    except (FileNotFoundError, UnsupportedInputError, ConfigError, TranscriptionError, StructuredOutputError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1
    except anthropic.AuthenticationError:
        print("Error: Claude rejected the API key. Check ANTHROPIC_API_KEY in your .env file.", file=sys.stderr)
        return 1
    except anthropic.APIError as err:
        print(f"Error: Claude API call failed: {err}", file=sys.stderr)
        return 1

    if result.speaker_map:
        print("\nSpeakers:")
        for guess in result.speaker_map.speakers:
            print(f"  {guess.label} -> {guess.name or '(unsure)'}   [{guess.evidence}]")

    tickets = result.tickets.tickets
    print(f"\nTickets ({len(tickets)}):")
    for i, t in enumerate(tickets, start=1):
        priority = t.priority.value if t.priority else "-"
        print(f"  {i}. {t.title}")
        print(f"     assignee: {t.assignee or '-'} | due: {t.due or '-'} | priority: {priority}")
        print(f'     quote: "{t.source_quote}"')

    paths = save_result(result, args.out, args.input.stem)
    print("\nSaved:")
    for name, path in paths.items():
        print(f"  {name}: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
