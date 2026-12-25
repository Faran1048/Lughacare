"""Two outbound calls, one private session. Python 3.11."""
import asyncio, audioop, base64, getpass, hashlib, hmac, html, io, json, os, re, secrets
import av, numpy as np, requests
from aiohttp import web
from deep_translator import GoogleTranslator
from app import speech

def encode(mp3):
    with av.open(io.BytesIO(mp3)) as src:
        res=av.AudioResampler(format='s16',layout='mono',rate=8000)
        raw=b''.join(f.to_ndarray().tobytes() for frame in src.decode(audio=0) for f in res.resample(frame))
        raw+=b''.join(f.to_ndarray().tobytes() for f in res.resample(None))
        return audioop.lin2ulaw(raw,2)

class Turn:
    def __init__(self):
        self.data=bytearray()
        self.quiet=self.voiced=0
    def feed(self,chunk):
        raw=audioop.ulaw2lin(chunk,2)
        if audioop.rms(raw,2)>380:
            self.voiced+=len(chunk)
            self.quiet=0
        elif self.voiced:self.quiet+=len(chunk)
        else:return
        self.data.extend(raw)
        if self.quiet>=6400 or len(self.data)>=192000:
            ok=self.voiced>=2000
            data=bytes(self.data)
            self.__init__()
            if ok:
                pcm=audioop.ratecv(data,2,1,8000,16000,None)[0]
                return np.frombuffer(pcm,dtype='<i2').astype('float32')/32768

class Bridge:
    def __init__(self,origin,sid,token,langs,genders,models):
        self.origin,self.sid,self.token=origin,sid,token
        self.langs,self.genders,self.models=langs,genders,models
        self.paths=['/'+secrets.token_urlsafe(24) for _ in langs]
        self.connections={}
        self.ready=set()
        self.end=asyncio.Event()
        self.busy=False
        self.jobs=set()
    def xml(self,i):
        url=self.origin.replace('https://','wss://')+self.paths[i]
        return ('<Response><Say>LughaCare automated translation. Speech will be transcribed and text sent to online services. Press one after the prompt to agree, or hang up. Wait for the tone.</Say>'
                f'<Connect><Stream url="{html.escape(url)}"/></Connect><Hangup/></Response>')
    def valid(self,path,sig):
        if path not in self.paths:return False
        return any(hmac.compare_digest(sig,base64.b64encode(hmac.digest(self.token.encode(),url.encode(),hashlib.sha1)).decode())
                   for url in (self.origin+path,self.origin+path+'/'))
    async def send(self,i,data):
        ws,stream=self.connections[i]
        for n in range(0,len(data),3200):
            await ws.send_json(dict(event='media',streamSid=stream,media=dict(payload=base64.b64encode(data[n:n+3200]).decode())))
        await ws.send_json(dict(event='mark',streamSid=stream,mark=dict(name='played')))
    def process(self,i,audio):
        src,dst=self.langs[i],self.langs[1-i]
        segments,_=self.models[i].transcribe(audio,language=src,task='transcribe',beam_size=3,condition_on_previous_text=False)
        text=' '.join(s.text.strip() for s in segments).strip()
        if not text:return
        try:
            result=requests.get('https://api.mymemory.translated.net/get',
                params={'q':text,'langpair':src+'|'+dst},timeout=7).json()
            if str(result['responseStatus'])!='200':raise ValueError()
            out=html.unescape(result['responseData']['translatedText']).strip()
        except (requests.RequestException,KeyError,ValueError):
            out=GoogleTranslator(source=src,target=dst).translate(text[:450])
        if not out:raise ValueError('Translation failed')
        return out
    async def relay(self,i,audio):
        try:
            out=await asyncio.wait_for(asyncio.to_thread(self.process,i,audio),22)
            if out:
                mp3=await asyncio.wait_for(speech(out,self.langs[1-i],self.genders[1-i]),12)
                data=encode(base64.b64decode(mp3))
                await self.send(1-i,data)
                await asyncio.sleep(len(data)/8000+.25)
        except Exception as e:
            print('Translation interrupted:',type(e).__name__)
            self.end.set()
        finally:self.busy=False
    async def websocket(self,request):
        if not self.valid(request.path,request.headers.get('X-Twilio-Signature','')):raise web.HTTPForbidden()
        i=self.paths.index(request.path)
        if i in self.connections:raise web.HTTPConflict()
        ws=web.WebSocketResponse(max_msg_size=65536)
        await ws.prepare(request)
        turn=Turn()
        try:
            async for msg in ws:
                d=json.loads(msg.data)
                event=d['event']
                if event=='start':
                    if d['start']['accountSid']!=self.sid or i in self.connections:break
                    self.connections[i]=(ws,d['start']['streamSid'])
                elif event=='stop':break
                elif i not in self.connections:continue
                elif event=='dtmf' and d['dtmf']['digit']=='1' and i not in self.ready:
                    self.ready.add(i)
                    if len(self.ready)==2:
                        tone=audioop.lin2ulaw((5000*np.sin(np.arange(2000)*2*np.pi*660/8000)).astype('<i2').tobytes(),2)
                        await asyncio.gather(self.send(0,tone),self.send(1,tone))
                        print('Both consented. Speak one at a time.')
                elif event=='media' and len(self.ready)==2:
                    if self.busy:
                        turn=Turn()
                        continue
                    sound=turn.feed(base64.b64decode(d['media']['payload'],validate=True))
                    if sound is not None:
                        self.busy=True
                        job=asyncio.create_task(self.relay(i,sound))
                        self.jobs.add(job)
                        job.add_done_callback(self.jobs.discard)
        finally:
            self.end.set()
            await ws.close()
        return ws

async def run():
    from faster_whisper import WhisperModel
    origin=input('Public HTTPS tunnel origin for port 8810: ').strip().rstrip('/')
    if not re.fullmatch(r'https://[a-zA-Z0-9.-]+',origin):raise SystemExit('Invalid origin')
    sid=input('Trial Account SID: ').strip()
    if not re.fullmatch('AC[a-fA-F0-9]{32}',sid):raise SystemExit('Invalid SID')
    token=getpass.getpass('Trial auth token (hidden): ')
    url='https://api.twilio.com/2010-04-01/Accounts/'+sid
    def api(path,data=None):
        r=requests.request('GET' if data is None else 'POST',url+path+'.json',auth=(sid,token),data=data,timeout=15)
        if not r.ok:raise SystemExit('Twilio rejected request. Code '+str(r.json().get('code')))
        return r.json()
    if api('')['type']!='Trial':raise SystemExit('Paid accounts disabled')
    caller=input('Twilio voice number (+country code): ').strip()
    numbers=[input('Verified +92 mobile for '+s+': ').strip() for s in ('Urdu','English/German')]
    if not re.fullmatch(r'\+[1-9]\d{7,14}',caller) or len(set(numbers))!=2 or not all(re.fullmatch(r'\+923\d{9}',n) for n in numbers):raise SystemExit('Check numbers')
    verified={x['phone_number'] for x in api('/OutgoingCallerIds')['outgoing_caller_ids']}
    if not set(numbers)<=verified:raise SystemExit('Verify both recipients in Twilio first')
    langs=['ur',input('Other language en or de [en]: ').strip() or 'en']
    genders=[input(f'{l} playback male/female [female]: ').strip() or 'female' for l in langs]
    if langs[1] not in ('en','de') or any(g not in ('male','female') for g in genders):raise SystemExit('Invalid selection')
    models=[WhisperModel(name,device='cpu',compute_type='int8') for name in ('urdu','base')]
    bridge=Bridge(origin,sid,token,langs,genders,models)
    app=web.Application()
    app.router.add_get('/{path}',bridge.websocket)
    runner=web.AppRunner(app,access_log=None)
    await runner.setup()
    await web.TCPSite(runner,'127.0.0.1',8810).start()
    calls=[]
    try:
        print('Two callbacks, max 120 seconds per leg. Confirm both people agreed and trial units remain.')
        if input('Type CALL to dial: ')!='CALL':return
        for i,number in enumerate(numbers):
            if bridge.end.is_set():break
            result=await asyncio.to_thread(api,'/Calls',dict(To=number,From=caller,Twiml=bridge.xml(i),TimeLimit=120,Timeout=25))
            calls.append(result['sid'])
        try:await asyncio.wait_for(bridge.end.wait(),50)
        except asyncio.TimeoutError:
            if len(bridge.ready)==2:
                try:await asyncio.wait_for(bridge.end.wait(),100)
                except asyncio.TimeoutError:pass
    finally:
        for call in calls:
            try:api('/Calls/'+call,dict(Status='completed'))
            except (Exception,SystemExit):print('Check remaining call in Console. Provider time limit applies.')
        for job in bridge.jobs:job.cancel()
        await runner.cleanup()
if __name__=='__main__':asyncio.run(run())
