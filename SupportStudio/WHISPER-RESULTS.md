# LughaCare Urdu speech evaluation

The local Urdu microphone in calls and the business assistant uses the same fine-tuned Whisper Base model when urdu/model.bin is installed. English and German use browser recognition. Translation and voice playback are separate services. Use headphones and avoid personal details.

## Training and evaluation

Whisper-T4.ipynb runs one epoch on a Colab T4 with AdamW, learning rate 0.00001, mixed precision and batches of 16. The 51,773 recordings include 46,713 training examples, five rejected overlong labels, 1,024 development examples and 4,031 test examples.

| Evaluation | Word error | Character error |
| --- | ---: | ---: |
| Original Whisper Base, 64 development clips | 81.33% | 43.34% |
| Fine-tuned Whisper Base, same 64 clips | 31.33% | 12.27% |
| Fine-tuned Whisper Base, full official test | 36.45% | 13.86% |

The test scores describe transcription before INT8 conversion. Speaker IDs can overlap across splits. These figures do not predict translation quality, voice clarity or performance on a new speaker. The older CTC report uses different preprocessing and 4,027 clips.

## Live test

Run Start.bat on the host. Join two Chrome tabs using the printed room code, one English and one Urdu. Start only the Urdu mic, speak one sentence, pause, then mute. Compare the original caption with the intended sentence, check the English meaning and listen to playback. In Business assistant choose Urdu, press Speak and ask about opening hours. Repeat with new speakers and record omissions, substitutions, insertions and response time. WER equals total word edits divided by reference words. The final notebook cell accepts consented recordings and reference text.
