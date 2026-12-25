# LughaCare | Training and testing Urdu speech

## What runs where
The support assistant uses Chrome speech recognition and online voice generation. Ollama's local llama3.2:3b model uses the last six messages to classify indirect support questions. It selects a topic from the chosen business. Facts come from businesses.json. It cannot directly book a slot. A customer must review and submit the form. Explicit quick actions and common price questions go straight to the guide. The app also works without Ollama using rules. Chat settings lets you disable the local model.

Start.bat uses port 8765. Close previous instances on that port before starting. Use Chrome and open http://localhost:8765/assistant. This is a classroom demo with fictional business profiles. Use non-sensitive questions only. The staff key is printed in the host terminal. See BUSINESS.md for the staff flow. Recent chats live in session storage and requests use the same browser profile on that origin. The older Figma plugin now also generates four illustrative support screens. It does not create a hosted Figma link.

## Completed expanded CPU run
All five shards passed SHA-256 verification. We pooled 47,742 examples, excluded 58 unusable ones and trained for six passes on 45,300 recordings. We used 2,384 development clips to select pass six. The held-out 4,027 usable test clips gave 84.50% WER and 37.98% CER. See Speech-report.html and expanded/results.json. Keep Chrome for live demos. The included expanded/resume.pt is for resuming an existing experiment. For a fresh run, use a clean project copy without the expanded directory.

## Experiment 1 | CPU baseline
The included checkpoint was trained locally. See experiment/results.json for every epoch and sample errors. Data comes from https://huggingface.co/datasets/HowMannyMore/urdu-audiodataset. These are clips, with repeated speakers. Five of 5,324 training rows and four of 4,031 test rows did not pass the text and length checks. A fixed seed separates 5,054 training and 265 development clips. The split is by recording. Speakers can overlap. Do not describe it as speaker-independent.

The baseline resamples to 16 kHz, groups short-time Fourier magnitudes into 64 frequency bands and learns character sequences with residual convolutions and CTC loss. It strips unsupported characters and uses greedy decoding. Six epochs lowered training loss from 2.7595 to 1.5104. The checkpoint with the lowest development character error rate was scored on 4,027 test clips. It had 98.25% word error and 49.01% character error. It misses many words. Keep this model for comparison only.

1. Record a 3–10 second Urdu sentence in Windows Sound Recorder using WAV or MP3. Keep the speaker's permission. Avoid music, personal details and overlap.
2. Run TestVoice.bat from the extracted project. Select the file and enter the exact Urdu reference. Compare the recognized string and both error rates. This tests the expanded model independently of Chrome. Run py -3.11 VoiceTest.py without flags for the smaller pilot.
3. If the environment is missing dependencies, use Python 3.11 and run py -3.11 -m pip install numpy scipy soundfile torch pyarrow requests
4. For reproduction, run py -3.11 chunks.py to retrieve data. Run py -3.11 train_cpu.py in a fresh copy to avoid replacing the included checkpoint. For the expanded CPU experiment run py -3.11 queue_training.py after the download. It verifies checksums, combines training and validation recordings, reserves 5% of usable rows for development and keeps the original test partition. Results go to expanded/results.json. To test that checkpoint use py -3.11 VoiceTest.py --expanded. The larger run can take hours. Use AC power. Re-running resumes at the last complete expanded epoch.

## Experiment 2 | GPU Whisper fine-tuning
1. At https://colab.research.google.com choose File → Upload notebook → Whisper-51773.ipynb. Select Runtime → Change runtime type → GPU. Run the install cell. If Colab requests a session restart, do that before running the remaining cells.
2. Approve access to your own Drive only if you agree to store checkpoints under MyDrive/LughaCare-ASR-v1. Keep several GB free. Run the setup cell. Check the printed corpus sizes and speaker overlap. Colab downloads the dataset separately.
3. This custom experiment combines the original train and validation sets. It uses 46,718 training examples, 1,024 development examples and 4,031 original test examples. The notebook compares the pretrained and fine-tuned model on the same 64 development recordings. The final test is separate. The small CPU model uses a different split and normalization, so do not directly attribute differences in scores to the architecture alone.
4. Run training. Checkpoints include model and optimizer state every 1,000 examples. If a session ends, open a GPU runtime again and rerun the notebook from setup with the same Drive folder. A full run may take multiple sessions. To start a new experiment use a different folder. Keep FULL_TEST=True for the final report. A short test is preliminary.
5. Save the downloaded LughaCare-model.zip. Extract it inside the project with urdu/model.bin beside the other files in urdu. Run Start.bat on the host and select Urdu in Live translation. Check for Custom Urdu Whisper. This changes Urdu live calls only. Move the urdu folder aside and restart to revert.
6. The last notebook cell accepts your own recording and an exact Urdu transcript, then prints recognized text, WER and CER. Upload only consented audio. Compare an unfamiliar speaker, a quiet room, a noisy room and natural Urdu-English code switching. Record failures too.

## Evaluation protocol
WER = (word substitutions + deletions + insertions) / reference word count. CER applies the same formula to characters. Lower is better. Neither metric measures translation quality. Compare meaning and prices with a bilingual reviewer, and measure delay from end of speech to first audible response. Use study.csv for user testing. No participant study is claimed.

Suggested prompts
- بال کٹوانے کے کتنے پیسے ہیں؟  Expect the sample salon's 1,200 rupee service.
- آپ کتنے بجے کھلتے ہیں؟  Check the hours against the selected business.
- مجھے کل کا وقت چاہیے۔  Check the day and time manually before submitting.
- دانتوں کی صفائی کتنے کی ہے؟  Select Smile Dental and check 3,500 rupees.
- Do you offer home visits?  Look for staff handoff when the guide has no verified answer.

HCI checks include visible microphone and processing states, keyboard navigation, clear recovery from failed recognition, stop and replay, right-to-left rendering, consistent action locations, returning to an earlier conversation, and cancellation. Ask a new user to find a price, make a request, recover a previous answer and cancel. Report completion count, time and observed errors.


