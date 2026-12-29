# LughaCare • Android hotspot demo

## 1. Install the phone app once
1. Use two Android 8.0 or newer phones. On this laptop, open Desktop → lughacare → SupportStudio. For a portable copy, extract the full ZIP first.
2. Connect phone A by USB, unlock it and choose File transfer. In File Explorer copy LughaCare.apk to the phone's Download folder. Repeat with phone B.
3. On each phone use Files → Downloads → LughaCare.apk → Install. This is a locally signed demo. If prompted, allow that file manager to install this APK only if you trust the file, then turn that permission off again. Keep Play Protect on. No rooting, USB debugging, certificates or QR codes are required.

## 2. Start the laptop server
1. Turn on mobile data and the password-protected hotspot on phone A. Join that Wi-Fi on the laptop and phone B. Keep mobile data available for online translation and synthesized voices. The APK uses local Wi-Fi to reach the laptop. No call goes to a cellular number.
2. Close the previous tunnel windows. Run Hotspot.bat in SupportStudio. Leave the new window open. Do not start Mobile.bat or Mobile-Alternative.bat.
3. This laptop has a local runtime shortcut. A fresh copy needs Python 3.11 with the Windows py launcher. Its first run installs libraries and downloads multilingual Whisper Base. The fine-tuned Urdu model is already in urdu/. Wait for READY ON THIS WI-FI.
4. If Windows asks about Python networking, use only a trusted private hotspot. Do not turn off the firewall. The server listens on the laptop Wi-Fi address, TCP port 8844. No router port forwarding is needed.
5. Enter the laptop IPv4 address (without https or port), 16-character Server ID and six-digit Room PIN from the terminal on BOTH phones. Spaces in the ID are optional. These values change when you restart. Do not post them publicly.
6. Tap Connect to laptop. The app uses TLS with a manually checked certificate fingerprint prefix and a room PIN. Use this demo only on a trusted network with sample information.

## 3. Test a live translated call
- Phone A: Urdu, Female. Phone B: English, Male. The voice selection is what that person hears. Press Start a translated call → Join room on both. Leave the different example numbers unchanged. They are room labels only.
- When the contact appears on A, tap Call partner. B taps Accept. Grant microphone access while using the app on each device. Keep both apps open and screens awake. Use headphones or separate rooms. First mute phone B to avoid echo.
- Wait for Listening on A. Say **آپ کی دکان کتنے بجے کھلتی ہے؟** Then pause for a second. B should hear **What time does your shop open?** Compare the original caption and English result.
- Mute A and unmute B. Say **What time do you open tomorrow?** A should hear **آپ کی دکان کل کتنے بجے کھلے گی؟** Both phones can hear even while muted. Muting is optional with headphones. Let playback finish before replying.
- Use Replay last voice or type a sentence to test the connection separately. End call releases the room. Rejoin on both phones for a new call.

## 4. Test the teacher's voice
1. From the connected app home, choose Urdu, Noor Salon and Ask the voice assistant. Tap Speak once per question. Start at Listening, speak clearly at normal pace, then pause. Use the transcript to separate recognition errors from answer errors.
2. Try **مجھے بال کٹوانے ہیں۔** (haircut, 1,200 rupees), **کیا آس پاس گاڑی پارک کرنے کی جگہ ہے؟** (free parking behind the salon), or **مجھے کل کے لیے اپائنٹمنٹ چاہیے۔** (booking information).
3. Return to the home screen, select Smile Dental and try **مجھے دانتوں کی صفائی کروانی ہے۔** (3,500 rupees). Ask again in different words. Unmatched questions use general business rules. The assistant does not give diagnoses, complete transactions or send real staff requests from Android.
4. The supplied CSV contains 201 prompts, not recordings. Exact Urdu and English prompt matching and approximate text retrieval are separate from Whisper training. A close match is labelled approximate. Use original text for assessment. Sample prices and hours are in businesses.json.
5. The laptop browser assistant also uses the updated guide. Run Start.bat, select host and open http://localhost:8765/assistant. This is optional.

## 5. If something fails
- Cannot reach laptop: check that the IP matches the Wi-Fi IPv4 address shown by ipconfig. A VPN, public-network firewall policy or hotspot client isolation can prevent device-to-laptop traffic. Try a separate trusted Wi-Fi router with all three devices, restart Hotspot.bat and pair again. If the wrong adapter is selected, run the Python environment's hotspot.py with the laptop Wi-Fi IPv4 as its only argument.
- Wrong server ID or PIN: use the latest terminal values. If a phone leaves abruptly, give the room 35 seconds to expire before rejoining.
- Captions but no sound: check media volume, Bluetooth and Replay. Android's installed text-to-speech engine is the fallback. Install Urdu/English voices on the phones if available. Device voices can differ from the requested voice.
- No speech: check microphone permissions, wait for Listening, close other recording apps and try a short phrase in a quiet room. If it fails, type the same phrase. Rejoin after changing networks.
- No tunnel is used. Whisper runs locally. Exact phrase translations use the local bilingual table. Other text may go to MyMemory or Google. Microsoft synthesis may receive text, and the device speech engine may use network services. Only selected demo voices are cached. This is not a fully offline translator. Do not use confidential, payment or medical data.
- Press Ctrl+C on the laptop when finished.

## Reproduction
Run python -m unittest test_guide test_mobile test_desk with the host dependencies installed. Run python check_hotspot.py for a two-client TLS simulation using the synthetic samples in mobile-tests/. To rebuild the demo APK, use Android/build.ps1 with JDK 21 and the Android 35 platform and build-tools 35.0.0, extracted as android-35 and android-15 under a separate SDK folder. Pass -Sdk, -Java and -Out paths. The script creates a local demo signing key if missing. A different signing key requires uninstalling the previous demo first.
