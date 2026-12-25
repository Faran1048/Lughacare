**LughaCare**



LughaCare is an ML-based project focused on voice processing and language assistance.



**## Current Development Progress**



\- Voice Activity Detection (VAD)

\- Automatic Speech Recognition (ASR)

\- Text-to-Speech (TTS) using Edge TTS

\- Google Colab-based development environment

\- Gradio interface for application testing



**## Technologies**



\- Python

\- Google Colab

\- Gradio

\- Edge TTS

\- Machine Learning



**## Project Status**



Currently under active development.



New features, improvements, experiments, and testing results will be added progressively.



\## Repository Structure



\- `notebooks/` — ML development notebooks

\- `screenshots/` — Development progress screenshots



**## Developer**



Faran Ahmad


## Current app · SupportStudio

[Start the browser demo](SupportStudio/README.md) · [Business assistant](SupportStudio/BUSINESS.md) · [Phone trial](SupportStudio/PHONE.md) · [Whisper evaluation](SupportStudio/WHISPER-RESULTS.md)

On Windows, run **SupportStudio/Start.bat** with Python 3.11 and choose host mode. Open http://localhost:8765 in Chrome. Choose the voice you want to hear before joining, or open Voice & chat settings in the assistant. Use headphones and fictional examples. Translation and voice playback use online services.

The bundled Urdu model is an INT8 export of fine-tuned [Whisper Base](https://huggingface.co/openai/whisper-base). See [the T4 training notebook](SupportStudio/Whisper-T4.ipynb) for the latest run on the [Urdu corpus](https://huggingface.co/datasets/HowMannyMore/urdu-audiodataset). The raw recordings and local chat database are excluded. The telephone prototype has passed simulated tests. Live carrier delivery remains unverified.
