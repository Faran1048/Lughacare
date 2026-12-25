# LughaCare | Live voice translation

Start with TRAINING.md for the latest 51,773-clip experiment and assistant setup. The following instructions describe the smaller original split and the call interface.
Faran Ahmad · Ajwad Khurshid | ML + HCI evaluation build

## Rehearse first
Use two Windows laptops with Python 3.11 or 3.12 (py launcher), Chrome, headphones, internet and a trusted private Wi-Fi or mobile hotspot. Extract all files on both machines. Run Start.bat on both. Initial installation needs internet. If py selects a newer incompatible version, create the environment first with py -3.11 -m venv .venv in this folder.

1. Host presses Enter. Allow Python through the private firewall only. Copy the displayed Wi-Fi IPv4 address and room code. Use ipconfig if multiple IPs appear.
2. Guest enters that IP without a port. Both open http://localhost:8765 in Chrome on their own laptop. Keep both terminals running. For one-laptop practice run only the host and use two tabs, muting one mic at a time.
3. Enter the same code. Teacher selects Urdu. Partner selects English. Join, click Start microphone on both and allow Chrome mic access. The chosen language is both your input and your playback language.
4. Ask میرا آرڈر کب پہنچے گا؟ Pause. Check that the partner hears an English question about order arrival. Reply “It will arrive tomorrow.” Confirm the Urdu answer mentions کل. Try a new sentence, numbers and a name. Leave both sides and rejoin with German. Try “Wo ist meine Bestellung?”
5. Use Replay if necessary. Expand Original to inspect recognition errors. Type to isolate recognition from translation failures. Run python check.py in the activated environment for a network smoke test. If the partner is unreachable check network isolation and firewall. Restart host for a fresh room if an abandoned tab occupies a slot.

## Scope and privacy
One pair per host. Sentence by sentence, with a pause for processing. Listening stops locally during translation and playback. Avoid overlapping speech. Original audio isn't played to the other party. The partner can inspect original text. Chrome recognition may transmit speech online. MyMemory and fallback Google translation process text. Edge TTS and fallback Google TTS process translated text. Browser voices are the last fallback. Services may rate-limit or retain data. Use invented examples only. LAN traffic is unencrypted. Never publish the port. This classroom prototype lacks production authentication, guaranteed availability and verified translation accuracy.

## ML experiment
Open https://colab.research.google.com and upload Urdu.ipynb. Select T4 GPU. Run install first and restart runtime if prompted, then remaining cells. Colab fetches https://huggingface.co/datasets/HowMannyMore/urdu-audiodataset directly. Check rights before redistribution. download.py is optional for a local copy. Do not run it concurrently in the same folder.

51,773 clips across 5,324 train, 42,418 validation and 4,031 test. These are recordings, not individual speakers. The notebook fine-tunes Whisper base for Urdu transcription only. It compares raw word and character edit rates on 64 fixed test recordings before and after training. Lower is better. Report shared speakers and sample size. Keep validation for tuning. Do not claim full-test performance or translation improvement. Check with unfamiliar live voices too.

Extract LughaCare-model.zip next to app.py on host so urdu/model.bin exists. Restart Start.bat. Urdu now uses recorded chunks sent to the host for faster-whisper CPU inference. A volume threshold detects pauses. Adjust .021 in index.html if room noise triggers false turns. Rename urdu to urdu-backup and restart for browser recognition. English and German stay on Chrome. Translation and voice generation are external services throughout.

## HCI and Figma
In Figma Desktop open a blank design. Plugins → Development → Import plugin from manifest → manifest.json. Run LughaCare. Present the Join room frame and click the button text. Listening advances to an example translation after two seconds. Try mute and restart. The second row adds four support chat screens. These are editable illustrative frames. The browser is the functional prototype.

Visibility of status appears in connection and listening labels. User control comes from mute, leave and replay. Disabled sending before pairing prevents mistakes. Captions, automatic text direction, keyboard focus and reduced motion support different access needs. The original text helps participants detect mistranslations.

With consent, ask five new users to join without coaching, exchange a question and answer, recover a missed phrase and leave. Observe where they pause. Record anonymous results in study.csv. Time from end of speech to start of partner audio. Have a bilingual observer judge meaning separately from speed. Report successes out of attempts, median delay and task ease (1 very difficult to 7 very easy). Revise the most common failure and repeat. No user study results are assumed.

