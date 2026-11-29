import requests
from dotenv import load_dotenv
import os
import assemblyai as aai
import json

# Create the Session once and reuse it for every request.
# session = requests.Session()

load_dotenv()

aai.settings.api_key =  os.getenv("ASSEMBLY_AI_KEY")

config = aai.TranscriptionConfig(
    speaker_labels=True,
    speakers_expected=3
)

AUDIO_FILE = "samples/meeting1.mp3"
OUTPUT_FILE = "samples/meeting1_audio_transcript.json"

transcript = aai.Transcriber().transcribe(AUDIO_FILE, config=config)

if transcript.status == aai.TranscriptStatus.error:
    raise RuntimeError(f"Transcription Failed: {transcript.error}")

turns = [
    {
        "speaker" : f"Speaker {u.speaker}", # "Speaker A, Speaker B .."
        "text": u.text,
        "start_ms" : u.start,
        "end_ms" : u.end
    }
    for u in transcript.utterances
]

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(turns, f, indent=2, ensure_ascii=False)

print(f"Saved {len(turns)} turns to {OUTPUT_FILE}")
for t in turns[:5]:
    print(f"{t['speaker']} : {t['text']}")