"""Private two-phone room. No PSTN access. Run from Mobile.bat."""
import asyncio, base64, io, json, re, secrets, threading, time, os, subprocess, webbrowser
from pathlib import Path
from flask import Flask, request, abort, send_from_directory
from waitress import serve
import qrcode, requests
from app import speech
from PIL import Image,ImageDraw
from urllib.parse import urlparse

root=Path(__file__).resolve().parent
app=Flask(__name__,static_folder=None)
app.config['MAX_CONTENT_LENGTH']=3800000
room=secrets.token_urlsafe(22)
users={}
lock=threading.Lock()
models={}
gpu=threading.Lock()
call=None
public=''
stopping=threading.Event()
alternate_mode=False
port=int(os.environ.get('LUGHACARE_PORT','8822'))
local=f'http://127.0.0.1:{port}'
def png(im):
    b=io.BytesIO()
    im.save(b,'PNG')
    return b.getvalue(),'image/png'
@app.after_request
def protect(r):
    if request.method=='GET' and r.mimetype in ('text/html','text/css','text/javascript','application/javascript') and 'gzip' in request.headers.get('Accept-Encoding',''):
        import gzip
        r.direct_passthrough=False
        r.set_data(gzip.compress(r.get_data()))
        r.headers['Content-Encoding']='gzip'
        r.headers['Vary']='Accept-Encoding'
        r.headers.pop('ETag',None)
    r.headers.update({'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','Permissions-Policy':'microphone=(self), camera=()'})
    return r
@app.get('/')
def home():return send_from_directory(root,'mobile.html')
@app.get('/<name>')
def asset(name):
    if name in ['mobile.js','mobile.css','mobile.webmanifest','mobile-sw.js']:return send_from_directory(root,name)
    if name in ['192.png','512.png']:
        n=int(name[:-4])
        im=Image.new('RGB',(n,n),'#104938')
        draw=ImageDraw.Draw(im)
        for i,h in enumerate([.18,.38,.62,.31,.47,.24]):
            x=n*(.225+i*.11)
            draw.rounded_rectangle((x-n*.035,n*(1-h)/2,x+n*.035,n*(1+h)/2),n*.035,fill='#d4fa87')
        return png(im)
    abort(404)
@app.get('/host/<secret>')
def host(secret):
    if not secrets.compare_digest(secret,room) or request.host!=urlparse(local).netloc:abort(404)
    if alternate_mode:
        if 'status' in request.args:
            return dict(url=public,qr=base64.b64encode(png(qrcode.make(public+'/#'+room))[0]).decode() if public and public!=request.args.get('status') else '')
        return """<meta name=viewport content="width=device-width"><title>LughaCare · Live QR</title>
        <body style="background:#103f36;color:white;font:19px system-ui;text-align:center;padding:4vh">
        <h1>LughaCare · Live QR</h1><p id="state">Connecting…</p>
        <img hidden id="code" width="320" alt="Private QR"><p id="address"></p>
        <p>Keep this laptop awake. If the code changes, scan again on both phones.</p>
        <button style="padding:14px;border-radius:12px" id="stop">Stop phone server</button>
        <script>
        let url='',done=false;
        const code=document.getElementById('code'),state=document.getElementById('state'),addr=document.getElementById('address');
        function clearQR(msg){url='';code.hidden=true;addr.textContent='';state.textContent=msg}
        async function update(){
          try{
            let data=await (await fetch(location.pathname+'?status='+encodeURIComponent(url),{signal:AbortSignal.timeout(5000)})).json();
            if(done)return;
            if(!data.url)clearQR('Connecting to the internet… Wait for the new code.');
            else if(data.qr){url=data.url;code.src='data:image/png;base64,'+data.qr;code.hidden=false;addr.textContent=url;state.textContent='Connected · Scan this private code on both phones'}
          }catch{clearQR('Host offline. Restart Mobile-Alternative.bat.')}
          if(!done)setTimeout(update,3000)
        }
        document.getElementById('stop').onclick=async()=>{
          if(confirm('Disconnect both phones and stop the server?')){
            let r=await fetch(location.pathname,{method:'POST',headers:{'X-Stop':'yes'}});
            if(r.ok){done=true;clearQR('Server stopped.')}
          }
        };update()</script>"""
    link=(public or local)+'/#'+room
    code=base64.b64encode(png(qrcode.make(link))[0]).decode()
    return f"""<meta name=viewport content="width=device-width"><body style="background:#103f36;color:white;font:20px system-ui;text-align:center;padding:4vh">
    <h1>LughaCare · Connect two phones</h1><p>{'Scan on both phones. Keep this link private.' if public else 'Local test only. Use Mobile.bat for two phones.'}</p>
    <img alt="Room QR" width=320 src="data:image/png;base64,{code}"><p><a style="color:#cff58b" href="{link}">Open private room</a></p>
    <p>Use different numbers. Keep both screens open.</p></body>"""
@app.post('/host/<secret>')
def stop_host(secret):
    if not alternate_mode or request.host!=urlparse(local).netloc or secret!=room or request.headers.get('X-Stop')!='yes':abort(404)
    stopping.set()
    return {}
def partner(uid):return next((k for k in users if k!=uid),None)
def finish(reason):
    global call
    if not call:return
    for uid in users:
        users[uid]['events']=[dict(type='ended',id=call['id'],reason=reason)]
    call=None
def clean(now):
    if call and not call['live'] and now-call['at']>45:finish('No answer')
    for uid in list(users):
        if now-users[uid]['seen']>35:
            finish('Disconnected')
            del users[uid]
def synth(text,lang,gender):
    import hashlib
    path=root/'demo-voices'/(hashlib.sha256((text+lang+gender).encode()).hexdigest()+'.mp3')
    if path.is_file():return base64.b64encode(path.read_bytes()).decode()
    try:return asyncio.run(asyncio.wait_for(speech(text,lang,gender),7))
    except Exception:return ''
def translate(text,src,dst):
    if src==dst:return text
    import guide
    local_phrase=guide.phrase(text,src,dst)
    if local_phrase:return local_phrase
    try:
        r=requests.get('https://api.mymemory.translated.net/get',params={'q':text,'langpair':src+'|'+dst},timeout=(3,4)).json()
        if str(r['responseStatus'])!='200':raise ValueError()
        import html
        return html.unescape(r['responseData']['translatedText']).strip()
    except Exception:
        from deep_translator import GoogleTranslator
        # Bound the provider wait without changing global requests settings.
        return translators.submit(GoogleTranslator(source=src,target=dst).translate,text).result(timeout=5)
from concurrent.futures import ThreadPoolExecutor
translators=ThreadPoolExecutor(max_workers=2)
def transcript(d,src):
    text=str(d.get('text','')).strip()[:150]
    if not text:
        import av
        raw=base64.b64decode(d['audio'],validate=True)
        if not raw.startswith((b'\x1aE\xdf\xa3',b'RIFF',b'OggS')) and raw[4:8]!=b'ftyp':raise ValueError()
        with av.open(io.BytesIO(raw),options={'protocol_whitelist':'pipe'}) as container:
            if container.format.name not in ['mov,mp4,m4a,3gp,3g2,mj2','matroska,webm','wav','ogg']:raise ValueError()
            if container.duration and container.duration>22000000:raise ValueError()
        with gpu:
            segments,_=models[src].transcribe(io.BytesIO(raw),language=src,task='transcribe',beam_size=1,vad_filter=True,condition_on_previous_text=False)
            text=' '.join(s.text.strip() for s in segments).strip()[:150]
    return text
def turn(d,src,dst,gender,progress=lambda stage:None):
    text=transcript(d,src)
    if not text:return dict(error='No words detected. Try again closer to the microphone.')
    progress('Translating')
    out=translate(text,src,dst)
    if not out:raise ValueError()
    progress('Preparing voice')
    return dict(original=text,out=out,audio=synth(out,dst,gender),mid=secrets.token_hex(10))

def work_turn(job,d,me,peer):
    def progress(stage):
        job['stage']=stage
        print('Call:',stage,round(time.monotonic()-job['start'],1),'s',flush=True)
    try:
        progress('Recognizing speech' if d.get('audio') else 'Text received')
        result=turn(d,me['lang'],peer['lang'],peer['gender'],progress)
        progress('Result ready')
    except Exception as exc:
        print('Call failed:',job['stage'],type(exc).__name__,flush=True)
        result=dict(error=job['stage']+' failed. Retry or type a short message.')
    with lock:
        job['result']=result
        if job.get('android') and call and call['id']==job['call'] and 'out' in result:
            peer['events'].append(dict(type='relay',id=call['id'],data=result))
            peer['events']=peer['events'][-12:]
@app.post('/invite')
def invite():
    if request.headers.get('X-Room')!=room:abort(403)
    return png(qrcode.make((public or local)+'/#'+room))
@app.post('/api/<op>')
def api(op):
    global call
    if request.headers.get('X-Room')!=room:abort(403)
    uid=request.headers.get('X-Device','')
    if not re.fullmatch('[a-f0-9-]{32,40}',uid):abort(403)
    d=request.get_json()
    with lock:
        now=time.monotonic()
        clean(now)
        if op=='register':
            number=re.sub(r'[ ()-]','',d.get('number',''))
            if re.fullmatch('03[0-9]{9}',number):number='+92'+number[1:]
            if not re.fullmatch(r'\+[1-9][0-9]{7,14}',number):return dict(error='Use +92 followed by 10 digits or a local 03 number.')
            if d.get('lang') not in ('ur','en','de') or d.get('gender') not in ('male','female'):abort(400)
            if call:return dict(error='End the call first.')
            if any(k!=uid and u['number']==number for k,u in users.items()):return dict(error='Choose a different number for each phone.')
            if len(users)==2 and uid not in users:return dict(error='Both places taken. Wait 35 seconds after closing a phone.')
            users[uid]=dict(number=number,seen=now,events=[],lang=d['lang'],gender=d['gender'],busy=False)
            return dict(number=number)
        if uid not in users:return dict(expired=True,error='Reconnect to the room.')
        me=users[uid];me['seen']=now
        other=partner(uid)
        peer=users.get(other)
        if op=='poll':
            events=me['events'];me['events']=[]
            job=me.get('job')
            result={}
            if job and call and job['call']==call['id'] and d.get('ticket')==job['ticket']:
                result=dict(ticket=job['ticket'],stage=job['stage'],result=job.get('result'))
            return dict(events=events,peer=peer and dict(number=peer['number'],lang=peer['lang']),**result)
        if op=='leave':
            finish('Left room');del users[uid];return {}
        if op=='dial':
            if call:return dict(error='Line busy.')
            if not peer or d.get('number')!=peer['number']:return dict(error='Invite that phone and check the number.')
            call=dict(id=secrets.token_hex(12),caller=uid,at=now,live=False)
            peer['events'].append(dict(type='ring',id=call['id'],number=me['number']))
            return dict(id=call['id'])
        if not peer or not call or call['id']!=d.get('id'):return dict(error='Call ended.')
        if op=='end':
            finish('Ended' if call['live'] else 'Declined' if uid!=call['caller'] else 'Cancelled')
            return {}
        if op=='accept' and not call['live'] and uid!=call['caller']:
            call['live']=True
            peer['events'].append(dict(type='accepted',id=call['id']))
            return {}
        if not call['live']:abort(409)
        if op in ('signal','relay'):
            if len(peer['events'])>=50:abort(429)
            peer['events'].append(dict(type=op,id=call['id'],data=d['data']))
            return {}
        if op!='turn':abort(409)
        existing=me.get('job')
        if existing and existing['call']==call['id'] and 'result' not in existing:
            if now-existing['start']<35:return dict(error='Previous turn still processing. Try again shortly.')
        job=me['job']=dict(call=call['id'],ticket=secrets.token_hex(10),stage='Received',start=now,android=d.get('android') is True)
        threading.Thread(target=work_turn,args=(job,d,me,peer),daemon=True).start()
        return dict(ticket=job['ticket'])

def tunnel_url(line):
    return next((url for url in re.findall(r'https://[a-z0-9]+(?:-[a-z0-9]+)*\.trycloudflare\.com(?=[\s/|]|$)',line)
                 if url!='https://api.trycloudflare.com'),None)

def reachable(url):
    # Keep the same tunnel alive across negative DNS cache periods.
    deadline=time.monotonic()+240
    attempt=0
    while time.monotonic()<deadline:
        try:
            page=requests.get(url+'/',timeout=25,allow_redirects=False)
            if page.status_code==200 and 'LughaCare' in page.text and '/mobile.js' in page.text:
                return True
            why='HTTP '+str(page.status_code)
        except requests.RequestException as err:
            why='waiting for public DNS' if any(x in str(err).lower() for x in ('getaddrinfo','failed to resolve','name resolution')) else type(err).__name__
        if attempt%3==0:print('Waiting for mobile page:',why,flush=True)
        attempt+=1
        time.sleep(5)
    return False

def alternate():
    global public
    args=['ssh','-T','-o','BatchMode=yes','-o','IdentityFile=none','-o','IdentitiesOnly=yes',
          '-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile=.mobile/localhost-run-hosts',
          '-o','ConnectTimeout=15','-o','ServerAliveInterval=12','-o','ServerAliveCountMax=3','-o','ExitOnForwardFailure=yes',
          '-R','80:'+urlparse(local).netloc,'nokey@localhost.run']
    proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
    try:
        def read_address():
          for line in proc.stdout:
            match=re.search(r'https://[a-z0-9-]+\.(?:app\.)?(?:lhr\.life|localhost\.run|lhr\.rocks|lhr\.domains)(?=[\s/\x1b]|$)',line)
            if match and 'tunneled with tls termination' in line:addresses.append(match.group())
        addresses=[]
        threading.Thread(target=read_address,daemon=True).start()
        start=time.monotonic()
        failures=0
        while proc.poll() is None and not stopping.is_set():
            if not addresses:
                if time.monotonic()-start>45:return
                stopping.wait(.5)
                continue
            address=addresses[-1]
            try:
                page=requests.get(address+'/',timeout=15,allow_redirects=False)
                ok=page.status_code==200 and 'LughaCare' in page.text and '/mobile.js' in page.text
            except requests.RequestException:ok=False
            if ok and proc.poll() is None:
                if public!=address:print('Phone page verified. Scan the Live QR.',flush=True)
                public=address
                failures=0
            else:
                failures+=1
                if failures>=2:public=''
                if failures>=3:return
            for _ in range(15 if ok else 3):
                if stopping.wait(1) or proc.poll() is not None:return
    finally:
        public=''
        proc.terminate()

def tunnel():
    global alternate_mode
    if '--alternate' in sys.argv:
        alternate_mode=True
        print('Live QR:',local+'/host/'+room,flush=True)
        webbrowser.open(local+'/host/'+room)
        while not stopping.is_set():
            alternate()
            if stopping.is_set():break
            with lock:
                finish('Disconnected')
                users.clear()
            print('Reconnecting. The QR will refresh automatically.',flush=True)
            stopping.wait(6)
        return
    for attempt in range(1,5):
        print('Starting phone tunnel, attempt',attempt,flush=True)
        run_tunnel()
        if public:break
        time.sleep(4)
    print('Tunnel closed. Restart Mobile.bat to reconnect.',flush=True)

def run_tunnel():
    global public
    proc=subprocess.Popen(['cloudflared','tunnel','--url',local,'--no-autoupdate'],stderr=subprocess.STDOUT,stdout=subprocess.PIPE,text=True,encoding='utf8',errors='replace')
    candidate=None
    try:
        for line in proc.stdout:
            match=tunnel_url(line)
            if 'ERR ' in line or 'failed' in line.lower():print(line.strip()[:320],flush=True)
            if match:candidate=match
            if candidate and not public and 'Registered tunnel connection' in line:
                match=candidate
                print('Checking the live LughaCare page before creating your QR...',flush=True)
                if not reachable(match):
                    print('Could not verify the phone link.',flush=True)
                    return
                public=match
                print('Private QR ready. Open',local+'/host/'+room)
                webbrowser.open(local+'/host/'+room)
    finally:proc.terminate()
if __name__=='__main__':
    from faster_whisper import WhisperModel
    os.chdir(root)
    print('Loading Urdu and multilingual speech models...')
    models['ur']=WhisperModel('urdu',device='cpu',compute_type='int8',cpu_threads=4)
    models['en']=models['de']=WhisperModel('base',device='cpu',compute_type='int8',cpu_threads=4)
    import sys
    if '--phones' in sys.argv:
        from waitress import create_server
        server=create_server(app,host='127.0.0.1',port=0,threads=12)
        local='http://127.0.0.1:'+str(server.effective_port)
        threading.Thread(target=server.run,daemon=True).start()
        try:tunnel()
        finally:server.close()
    else:
        print(local+'/host/'+room)
        serve(app,host='127.0.0.1',port=port,threads=12)
