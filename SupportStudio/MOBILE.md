# LughaCare · Two-phone internet calls

## Host on Windows
Use Python 3.11 and cloudflared. Double-click Mobile.bat. First launch installs the phone app dependencies and downloads the multilingual Whisper Base model if missing. Urdu uses the included fine-tuned model. Keep the laptop awake, online and plugged in. This launcher only exposes the mobile app through a temporary Cloudflare HTTPS tunnel. Wait for the QR page. If no page opens, check the console for the local host link. If the tunnel fails, restart Mobile.bat and check that the network allows Cloudflare tunnels. No Twilio, SMS or SIM calling is involved.

## Two phones
1. Use Chrome on Android or Safari on iPhone. Scan the same QR on both devices. Keep this invitation private. Anyone with it can join an available slot. Use headphones or separate rooms.
2. Use 03000000001 on phone A and choose Urdu. Use 03000000002 on phone B and choose English. These are example room IDs. The app does not check ownership or dial them. Each person selects the translated voice they want to hear and joins.
3. Keep both pages open. On A, tap the online contact, then Call over internet. Accept on B. Allow microphone access on both. Optional alerts depend on browser permission. This demo needs active pages for ringing and is not a background push service.
4. Wait for Listening. On A say “آپ کی دکان کتنے بجے کھلتی ہے؟” and pause. B should hear a question about opening time. On B say “We open at ten in the morning.” Wait for Urdu playback on A. Compare original and translated captions. Use Replay if autoplay is blocked. Speak one at a time. Mute and use the text box if needed.
5. End the call and check duration in Recent calls. Clear removes the last twelve local history entries. Close the host console to end access. Each restart creates a fresh invitation. Open a new link if an installed shortcut expires.

## Technical notes
The laptop receives voice turns over HTTPS and performs speech recognition locally. Online translation and speech synthesis process text. Only translated audio and captions cross the WebRTC data channel. Signalling goes through the host. STUN assists discovery. If a direct channel is unavailable, the app relays the translated message through the host. This is turn-based and not end-to-end encrypted from the host. Use consented fictional examples. No payment credentials are required. Free external services can throttle requests. Latency depends on the laptop and network.

Use Install app or Add to Home Screen where supported. The app needs internet. It does not make offline calls. For local testing run python mobile.py without --phones, use its local host link in separate browsers, then run python -m unittest test_mobile for server checks.
