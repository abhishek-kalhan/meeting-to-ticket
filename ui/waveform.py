"""Draw the meeting as a flowing ribbon: one soft, leaf-like shape per turn, coloured by speaker,
with a brass pin where each ticket came from.

Pure functions that return HTML/SVG strings, so they are easy to test and reuse.
"""

from __future__ import annotations

import hashlib
import random
from html import escape

from meeting_to_ticket.schemas import Ticket, Transcript
from meeting_to_ticket.schemas.transcript import GENERIC_SPEAKER
from .palette import BRASS, LINE, LINEN, NEEDS_NAME_TONES, SPEAKER_TONES

WIDTH, HEIGHT = 1200, 160
TURN_GAP = 4.0
POINT_STEP = 16.0  # distance between control points along a turn


def speaker_colours(transcript: Transcript) -> dict[str, str]:
    """Stable colour per speaker; unnamed 'Speaker X' voices are plum (they need a name)."""
    colours, known, unknown = {}, 0, 0
    for speaker in transcript.speakers:
        if GENERIC_SPEAKER.fullmatch(speaker):
            colours[speaker] = NEEDS_NAME_TONES[unknown % len(NEEDS_NAME_TONES)]
            unknown += 1
        else:
            colours[speaker] = SPEAKER_TONES[known % len(SPEAKER_TONES)]
            known += 1
    return colours


def ticket_turn_index(transcript: Transcript, ticket: Ticket) -> int | None:
    """Find the turn a ticket's source quote came from (quotes may start with 'Name: ')."""
    quote = ticket.source_quote.strip().strip('"').lower()
    if ": " in quote[:40]:
        quote = quote.split(": ", 1)[1]
    probe = quote[:40]
    if not probe:
        return None
    for i, turn in enumerate(transcript.turns):
        if probe in turn.text.lower():
            return i
    return None


def _spans(transcript: Transcript) -> list[tuple[float, float]]:
    """x-range of each turn. Uses timestamps when every turn has them, else text length."""
    turns = transcript.turns
    if all(t.start_ms is not None and t.end_ms is not None for t in turns):
        weights = [max(t.end_ms - t.start_ms, 1) for t in turns]
    else:
        weights = [max(len(t.text), 1) for t in turns]
    usable = WIDTH - TURN_GAP * (len(turns) - 1)
    total = sum(weights)
    spans, x = [], 0.0
    for w in weights:
        width = usable * w / total
        spans.append((x, x + width))
        x += width + TURN_GAP
    return spans


def _smooth(points: list[tuple[float, float]]) -> str:
    """Catmull-Rom curve through the points, written as SVG cubic Bezier commands."""
    out = []
    for i in range(len(points) - 1):
        p0 = points[max(i - 1, 0)]
        p1, p2 = points[i], points[i + 1]
        p3 = points[min(i + 2, len(points) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out.append(f"C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    return " ".join(out)


def _turn_path(text: str, x0: float, x1: float, mid: float) -> str:
    """A leaf-like shape: pinched at both ends, swelling in the middle, slightly uneven like speech."""
    rng = random.Random(int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16))
    steps = max(int((x1 - x0) / POINT_STEP), 2)
    xs = [x0 + (x1 - x0) * i / steps for i in range(steps + 1)]
    heights = []
    for i in range(len(xs)):
        pos = i / steps
        envelope = (1 - abs(pos - 0.5) * 2) ** 0.7  # 0 at the ends, 1 in the middle
        heights.append((HEIGHT / 2 - 18) * envelope * rng.uniform(0.45, 1.0))
    top = [(x, mid - h) for x, h in zip(xs, heights)]
    bottom = [(x, mid + h * 0.8) for x, h in zip(xs, heights)][::-1]
    return f"M{top[0][0]:.1f},{mid:.1f} {_smooth(top)} {_smooth(bottom)} Z"


def waveform_html(transcript: Transcript, tickets: list[Ticket] | None = None) -> str:
    if not transcript.turns:
        return ""
    colours = speaker_colours(transcript)
    spans = _spans(transcript)
    mid = HEIGHT / 2 + 6
    parts = [
        f'<svg class="m2t-wave" viewBox="0 0 {WIDTH} {HEIGHT}" preserveAspectRatio="none" '
        f'role="img" aria-label="Meeting shape: {len(transcript.turns)} turns">',
        f'<line x1="0" y1="{mid}" x2="{WIDTH}" y2="{mid}" stroke="{LINE}" stroke-width="1"/>',
    ]
    for i, (turn, (x0, x1)) in enumerate(zip(transcript.turns, spans)):
        parts.append(
            f'<path class="m2t-turn" style="animation-delay:{min(i * 18, 600)}ms" '
            f'd="{_turn_path(turn.text, x0, x1, mid)}" fill="{colours[turn.speaker]}" opacity=".88">'
            f"<title>{escape(turn.speaker)}</title></path>"
        )

    for n, ticket in enumerate(tickets or [], start=1):
        idx = ticket_turn_index(transcript, ticket)
        if idx is None:
            continue
        x0, x1 = spans[idx]
        cx = (x0 + x1) / 2
        parts.append(
            f'<g class="m2t-marker"><title>Ticket {n}: {escape(ticket.title)}</title>'
            f'<line x1="{cx:.1f}" y1="22" x2="{cx:.1f}" y2="{HEIGHT}" stroke="{BRASS}" stroke-width="1"/>'
            f'<circle cx="{cx:.1f}" cy="12" r="10.5" fill="{BRASS}"/>'
            f'<text x="{cx:.1f}" y="16.5" text-anchor="middle" font-size="12.5" fill="{LINEN}">{n}</text></g>'
        )
    parts.append("</svg>")

    legend = "".join(
        f'<span class="m2t-key"><i style="background:{c}"></i>{escape(s)}</span>' for s, c in colours.items()
    )
    if tickets:
        legend += f'<span class="m2t-key m2t-key-ticket"><i style="background:{BRASS}"></i>Where each ticket came from</span>'
    return f'<div class="m2t-wave-panel">{"".join(parts)}<div class="m2t-legend">{legend}</div></div>'


def readout_html(items: list[tuple[str, str]]) -> str:
    """Large figures with small labels, in one row."""
    cells = "".join(
        f'<div class="m2t-read"><span class="m2t-read-n">{escape(v)}</span>'
        f'<span class="m2t-read-l">{escape(label)}</span></div>'
        for v, label in items
    )
    return f'<div class="m2t-readout">{cells}</div>'
