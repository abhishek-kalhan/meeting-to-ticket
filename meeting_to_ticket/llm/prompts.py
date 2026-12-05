"""All prompt text in one place, so it's easy to review and improve (and to track in git)."""

SPEAKER_ID_PROMPT = """Here is a meeting transcript where speakers have generic labels.
Work out each speaker's real first name, using only clues inside the transcript.
A good clue: someone is addressed by name, and that speaker replies next.

Rules:
- Return exactly one entry for each of these labels: {labels}
- If you are not sure about a speaker, set name to null. Do not guess.
- Keep evidence to one short sentence.

Transcript:
{transcript}"""

EXTRACTION_PROMPT = """Extract action items from this meeting transcript.

Rules:
- Only create a ticket for a clear commitment or an assigned task.
- Skip small talk, ideas with no decision ("maybe", "at some point"), and anything with no owner.
- If the same task is mentioned more than once (for example in a recap), create ONE ticket.
- Never invent a deadline or priority. Use null if it was not said or clearly implied.
- Use speaker names exactly as they appear in the transcript.
- source_quote must be copied from the transcript, not paraphrased.

Transcript:
{transcript}"""
