---
name: voice-sync
description: Builds a motion video around a supplied reference voiceover. Use whenever the user provides an audio voiceover file and wants visuals, kinetic text, captions and sound effects synced to it word by word. Never generate TTS instead of the supplied voice.
---

# Voice Sync

The supplied voiceover is the master clock. Never speed it up or slow
it down; the picture follows the voice.

1. Transcribe with word-level timestamps (faster-whisper or whisper,
   language uz/tr as spoken). Save words.json with start/end per word.
2. Build a beat map: sentence boundaries, emphasized words (numbers,
   brand names, slogans), pauses. Scene cuts land on sentence starts
   or strong beats, never mid-word.
3. Kinetic text appears exactly when its word is spoken; emphasized
   words get scale/RGB-split/underline hits on their timestamp.
4. Captions: word-by-word highlight synced to words.json.
5. Sound design under the voice: music ducked -12 dB under speech,
   whoosh on cuts, pop on word hits, ding on numbers, riser before
   the finale, impact on the slogan. No SFX masking consonants.
6. Mix to -14 LUFS integrated, true peak -1 dB. Check sync by
   sampling 5 timestamps against the transcript before delivery.
