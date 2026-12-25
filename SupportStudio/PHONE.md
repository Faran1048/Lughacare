# LughaCare phone trial

This prototype calls two different verified Pakistani mobile numbers. Each sees the Twilio caller ID. It cannot attach to a mobile call already in progress. Paid accounts are rejected. No dialling occurs until the local operator types CALL.

1. Use https://www.twilio.com/try-twilio with your +92 number. Check the Console for a trial voice number, Pakistan outbound permissions, remaining trial units, two concurrent calls and bidirectional Media Streams. Verify both consenting recipients under Verified Caller IDs. Stop if an upgrade or purchase is requested.
2. Use Windows with Python 3.11. In PowerShell run cloudflared tunnel --url http://127.0.0.1:8810 and keep it running. Expose only this dedicated phone port. Copy the HTTPS origin without a trailing slash. This temporary tunnel carries both audio streams through Cloudflare.
3. Open PhoneTrial.bat. Enter the origin, trial Account SID, hidden Auth Token, Twilio caller ID, two verified +923XXXXXXXXX numbers, second language and each listener's preferred voice. Never send credentials in chat. First use downloads dependencies and Whisper Base for English/German. The Urdu model is bundled.
4. Get both participants' agreement before dialling. The prompt is in English. Tell both participants beforehand that Twilio and Cloudflare carry the audio, Whisper transcribes locally, and MyMemory, Google and Microsoft voice services may process text. Use fictional, non-sensitive examples. No call recording is requested by the app.
5. Type CALL only after verifying all entries. Answer both phones. Follow any trial announcement and press 1 after the app prompt on each device. Wait for a tone. Take turns, pause at least one second, and wait for playback. Overlapping speech is discarded. Hang up to finish. Stop the tunnel with Ctrl+C. Check both legs in Twilio Console.
6. Each leg requests a 120 second limit. If either connection fails, check both calls in Console and end any active call. Provider trial eligibility, geographic permissions, service reliability and charges require live verification. No paid fallback.

At listed rates two Pakistan mobile legs and two streams cost 2 x (USD 0.1800 + 0.0044) per minute, excluding rental, taxes, billing increments and setup time. Check https://www.twilio.com/en-us/voice/pricing/pk and https://www.twilio.com/docs/usage/tutorials/how-to-use-your-free-trial-account.

For a no-dial check run test_phone.py with the phone environment. It simulates signed WebSocket traffic and verifies the consent gate, audio segmentation and disconnect. It does not test carrier delivery.
