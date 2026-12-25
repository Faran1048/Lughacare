# LughaCare • front desk & interpreter

Start.bat starts the complete Windows app. Press Enter for host. Open http://localhost:8765/assistant for the business assistant or / for translated calls. No room code is needed for the assistant. Keep the staff key private and separate from the call code. For the second laptop use the join instructions in README.md. An older instance on the same port must be closed first.

## Three-minute evaluation
1. Choose Noor Salon, set microphone language to Urdu and leave answers on Auto. Tap Speak and say بال کٹوانے کے کتنے پیسے ہیں؟ Expect 1,200 rupees. Try typed German “Wann haben Sie geöffnet?” and English “Where are you located?” in the same conversation. A fixed answer language overrides detection. Use headphones. Speech uses Chrome's recognizer and online speech synthesis. Use typed chat with Speak replies off for local FAQ lookup without voice providers.
2. Switch to Smile Dental. Ask دانتوں کی صفائی کتنے کی ہے؟ then “Book an appointment”. Choose a slot and submit. This creates a pending request. The time selector, not the spoken date, determines the reservation. All times are Pakistan time. Each business has one shared calendar and one-hour slots. Sunday is closed. Staff must approve.
3. Open /assistant in another tab on the host. Select Smile Dental, open Staff inbox and enter the separate staff key printed at startup. Load, confirm or decline. Back on the customer screen choose My requests → Refresh. Cancel a booking to release the time.
4. Ask an uncovered question such as “Do you have wheelchair access?” Review the text before sending it to staff. Respond manually in the indicated language from the staff inbox. Refresh the customer's request list and replay the answer. The staff inbox is asynchronous. Staff replies are verbatim.
5. Choose Live translation to demonstrate the independent two-person call. Use README.md for the Colab training experiment. Custom Whisper integration applies to calls only.

## Onboarding
Edit businesses.json and restart. Each profile has a unique slug, public name, opening and closing hours in 24-hour format, address, services and FAQ entries. Each service row contains English, Urdu, German, price in PKR and pipe-separated aliases. Each FAQ row contains aliases followed by the three answers. Only put public information in profiles. Test after changes using python test_desk.py with the virtual environment active. Tests assume the original example profiles.

## Operations and limits
All profiles are fictional. The FAQ engine matches explicit normalized aliases and keeps the last relevant service for price and booking follow-ups. For indirect questions, local Ollama can select relevant topics using recent messages. See TRAINING.md. Language heuristics can miss short, ambiguous and Roman Urdu messages. Select the preferred language if needed. No medical decisions, diagnosis, payments, SMS or external calendar synchronization are provided.

Requests and staff replies persist in desk.sqlite. The local browser stores a random bearer token for request access. Anyone using that browser profile can see the same requests. New conversation clears chat only. Clearing browser storage or closing Chrome Guest loses customer access. Staff can still see submissions. Staff access is host-only with one key across all businesses. A new key is generated each launch unless LUGHA_ADMIN is set in a private environment. LUGHA_DB can override the database path. Do not distribute the database, environment or model files with the demo.

Use only in a trusted classroom with synthetic data. Before public deployment implement HTTPS, verified accounts, tenant isolation, durable rate limiting and quotas, recovery and audit logs, encryption and backups, retention and deletion workflows, accessibility and load testing, privacy review of every processing provider, and reviewed business information. Do not collect patient data. Online TTS may fail or incur latency. The live call uses external translation services. Voice and interpreted meaning must be checked by participants.


