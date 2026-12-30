"""Suppress isolated impacts before decoding words. All frames use 16 kHz mono."""
import numpy as np
def sustained(audio):
    frames=audio[:len(audio)//320*320].reshape(-1,320)
    if len(frames)<12:return False
    rms=np.sqrt((frames**2).mean(axis=1))
    floor=min(.014,max(.003,float(np.percentile(rms,15))*2.4))
    active=(rms>=floor).astype(int)
    return active.sum()>=11 and np.convolve(active,np.ones(12,dtype=int),'valid').max()>=8
def recognize(model,stream,lang):
    from faster_whisper.audio import decode_audio
    from faster_whisper.vad import get_speech_timestamps,VadOptions
    audio=decode_audio(stream,sampling_rate=16000)
    if len(audio)>16000*22 or not sustained(audio):return ''
    marks=get_speech_timestamps(audio,VadOptions(threshold=.52,min_speech_duration_ms=235,min_silence_duration_ms=350,speech_pad_ms=180))
    if not marks:return ''
    segments,_=model.transcribe(audio[marks[0]['start']:marks[-1]['end']],language=lang,task='transcribe',temperature=0,beam_size=3,condition_on_previous_text=False)
    return ' '.join(s.text.strip() for s in segments if s.no_speech_prob<.70 and s.avg_logprob>-1.15).strip()[:150]
