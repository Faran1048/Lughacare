import asyncio, base64, secrets, socket, threading, time, webbrowser
from pathlib import Path
from flask import Flask, request, abort
from deep_translator import GoogleTranslator
import requests, edge_tts
from waitress import serve

app=Flask(__name__,static_folder=None)
app.config['MAX_CONTENT_LENGTH']=4000000
voices=dict(ur='ur-PK-UzmaNeural',en='en-US-JennyNeural',de='de-DE-KatjaNeural')
male=dict(ur='ur-PK-AsadNeural',en='en-US-GuyNeural',de='de-DE-ConradNeural')
key=secrets.token_hex(5)
remote=None
users={}
lock=threading.Lock()
model=None
speech_lock=threading.Lock()

def recognize_urdu(encoded):
    import io
    with speech_lock:
        data=io.BytesIO(base64.b64decode(encoded,validate=True))
        segments,_=model.transcribe(data,language='ur',task='transcribe',vad_filter=True,beam_size=3)
        return ' '.join(seg.text.strip() for seg in segments).strip()

@app.post('/voice/urdu')
def urdu_voice():
    d=request.get_json()
    if remote:
        r=requests.post(remote+'/voice/urdu',json=d,timeout=90)
        return r.content,r.status_code,{'Content-Type':'application/json'}
    if model is None or not d.get('audio'):
        return dict(available=model is not None)
    try:return dict(available=True,text=recognize_urdu(d['audio']))
    except Exception:return dict(error='Could not recognize this recording.'),422

@app.get('/')
def home():
    return Path(__file__).with_name('index.html').read_text(encoding='utf8')

async def speech(text,lang,gender="female"):
    data=bytearray()
    async for part in edge_tts.Communicate(text,(male if gender=="male" else voices)[lang]).stream():
        if part['type']=='audio': data.extend(part['data'])
    return base64.b64encode(data).decode()

import desk
@app.get('/studio.css')
def style():
    return Path(__file__).with_name('studio.css').read_text(encoding='utf8'),200,{'Content-Type':'text/css'}
@desk.lru_cache(maxsize=64)
def assistant_voice(text,lang,gender="female"):
    try:return asyncio.run(asyncio.wait_for(speech(text,lang,gender),10))
    except Exception:
        try:
            import io
            from gtts import gTTS
            buf=io.BytesIO()
            gTTS(text,lang=lang,timeout=6).write_to_fp(buf)
            return base64.b64encode(buf.getvalue()).decode()
        except Exception:return ''
@app.post('/voice/preview')
def preview():
    d=request.get_json()
    samples=dict(ur='السلام علیکم، میں آپ کی کیا مدد کر سکتا ہوں؟',en='Welcome. How can I help you today?',de='Willkommen. Wie kann ich Ihnen helfen?')
    lang=d.get('lang','ur')
    if lang not in samples:abort(400)
    try:return dict(audio=asyncio.run(asyncio.wait_for(speech(samples[lang],lang,d.get('gender')),10)))
    except Exception:return dict(error='Selected voice unavailable. Check your connection.'),503
desk.install(app,assistant_voice,lambda:remote)

@app.post('/<action>')
def api(action):
    d=request.get_json()
    if remote:
        try:
            r=requests.post(remote+'/'+action,json=d,timeout=100)
            return r.content,r.status_code,{'Content-Type':'application/json'}
        except requests.RequestException: return dict(error='Check host IP and Wi-Fi.')
    if d.get('key')!=key: return dict(error='Check room code.')
    uid=d['id']
    lang=d['lang']
    if lang not in voices: abort(400)
    with lock:
        now=time.monotonic()
        for i in list(users):
            if now-users[i]['seen']>120: del users[i]
        if action=='leave':
            users.pop(uid,None)
            return {}
        if action=='join':
            if len(users)>=2 and uid not in users: return dict(error='Room full.')
            users[uid]=dict(lang=lang,seen=now,q=[],gender="male" if d.get("gender")=="male" else "female")
        if uid not in users: return dict(error='Session expired. Reload to join.')
        me=users[uid]
        me['seen']=now
        peer=next((v for i,v in users.items() if i!=uid),None)
        if action in ['poll','join']:
            q,me['q']=me['q'],[]
            return dict(peer=peer and peer['lang'],messages=q,trained=model is not None)
        if not peer: return dict(error='Wait for a partner.')
        target=peer['lang']
    try:
        original=d.get('text','').strip()[:500]
        if action=='clip' and model and lang=='ur':
            import io
            original=recognize_urdu(d['audio'])
        if not original: return dict(error='No speech detected. Try again.')
        out=original
        if target!=lang:
            try:
                r=requests.get('https://api.mymemory.translated.net/get',params={'q':original,'langpair':lang+'|'+target},timeout=6).json()
                if str(r['responseStatus'])!='200': raise ValueError()
                import html
                import re
                out=re.sub(r'<[^>]*>', '', html.unescape(r['responseData']['translatedText'])).strip()
            except Exception:
                out=GoogleTranslator(source=lang,target=target).translate(original)
        if not out: raise ValueError()
    except Exception: return dict(error='Recognition or translation failed. Retry or type.')
    try: audio=asyncio.run(asyncio.wait_for(speech(out,target,peer["gender"]),10))
    except Exception:
        try:
            import io
            from gtts import gTTS
            buf=io.BytesIO()
            gTTS(out,lang=target,timeout=8).write_to_fp(buf)
            audio=base64.b64encode(buf.getvalue()).decode()
        except Exception: audio=''
    with lock:
        if not any(v is peer for v in users.values()): return dict(error='Partner left.')
        peer['q'].append(dict(original=original,out=out,audio=audio))
        peer['q']=peer['q'][-12:]
    return dict(original=original,out=out)

if __name__=='__main__':
    host=input('HOST: press Enter | JOIN: enter host IPv4 address > ').strip()
    if host:
        import ipaddress
        remote=f'http://{ipaddress.IPv4Address(host)}:8765'
    else:
        if Path('urdu/model.bin').exists():
            from faster_whisper import WhisperModel
            model=WhisperModel('urdu',device='cpu',compute_type='int8')
        print('Private staff key (host only):',desk.admin)
        print('Room code:',key,'Host addresses:',socket.gethostbyname_ex(socket.gethostname())[2])
    print('Open http://localhost:8765 in Chrome')
    serve(app,host='127.0.0.1' if remote else '0.0.0.0',port=8765,threads=10)


