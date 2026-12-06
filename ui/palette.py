"""Colour tokens: a botanical palette. Greens = speakers and actions, brass = tickets,
plum = something a person still has to do (an unnamed speaker)."""

SAGE = "#E9ECE4"     # page background (cool, green-tinted stone)
LINEN = "#F5F6F0"    # raised surfaces
LINE = "#D3D8CC"     # hairlines
PINE = "#1F2B24"     # text, sidebar
MUTED = "#66705F"
MOSS = "#2F4A3A"     # primary actions
BRASS = "#9C7E3F"    # ticket markers, step numbers
BRASS_LIGHT = "#C9AE6E"
PLUM = "#7A4A5E"     # needs a person
DANGER = "#9E3B32"

# One tone per named speaker: moss, sage, deep teal, olive, lichen, fern.
SPEAKER_TONES = ["#2F4A3A", "#6F8F78", "#3E6670", "#9A8F5E", "#A3B8A0", "#4F6B4A"]

# Unnamed voices ("Speaker A") stay in the plum family until a person names them.
NEEDS_NAME_TONES = ["#7A4A5E", "#A87891", "#5C3447", "#C39BAE"]
