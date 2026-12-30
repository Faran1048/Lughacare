"""Hotspot-only host for LughaCare Android. No SSH or internet tunnel."""
import re,ipaddress,socket,ssl,tempfile,os,secrets,hashlib,threading,time,sys
from pathlib import Path
from flask import Flask,request,abort
from werkzeug.serving import make_server
from werkzeug.serving import generate_adhoc_ssl_pair
from cryptography.hazmat.primitives import serialization
import mobile as m,desk,guide,visits
from collections import deque
os.chdir(Path(__file__).resolve().parent)
m.room=f'{secrets.randbelow(1000000):06d}'
app=Flask(__name__,static_folder=None)
app.config['MAX_CONTENT_LENGTH']=3800000
app.add_url_rule('/api/<op>',view_func=m.api,methods=['POST'])
failures=deque(maxlen=50)
gate=threading.Lock()
def private(ip):
    return any(ipaddress.ip_address(ip) in ipaddress.ip_network(c) for c in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','127.0.0.0/8'))
@app.before_request
def restrict():
    if request.method!='POST' or request.path not in ['/api/'+n for n in ('hello','register','poll','dial','accept','end','leave','turn','assistant','visits','review')]:abort(404)
    if not private(request.remote_addr):abort(403)
    if not secrets.compare_digest(request.headers.get('X-Room','').encode(),m.room.encode()):
        with gate:
            now=time.monotonic()
            if sum(t>now-60 for t in failures)>=12:abort(429)
            failures.append(now)
        abort(403)
@app.post('/api/hello')
def hello():return dict(connected=True)
@app.post('/api/visits')
def bookings():
    device=request.headers.get('X-Device','')
    if not re.fullmatch('[a-f0-9-]{32,40}',device):abort(403)
    return visits.schedule(request.get_json(),device)
@app.post('/api/review')
def review():
    d=request.get_json()
    lang=d.get('lang')
    if lang not in ('ur','en'):abort(400)
    try:
        text=m.transcript(d,lang)
        if not text:return dict(error='No clear speech. Try again.')
        return dict(original=text,suggestion=guide.suggest(text,lang) or text)
    except Exception:return dict(error='Could not hear the phrase. Please repeat.')
@app.post('/api/assistant')
def assistant():
    d=request.get_json()
    lang=d.get('lang','ur')
    b=desk.shops.get(d.get('shop','salon'))
    if lang not in ('ur','en') or not b:abort(400)
    try:
        t=m.transcript(d,lang)
        if not t:return dict(error='No speech detected. Please try again.')
        ans=visits.action_reply(t,lang,d.get("shop","salon"),request.headers.get("X-Device","")) or guide.reply(t,lang,b) or desk.answer(t,lang,b,None)
        return dict(original=t,intent=ans.get('intent',''),service=ans.get('service') or 0,suggested=ans.get('suggested',''),out=ans['text'],source=ans.get('source','Business guide'),audio=m.synth(ans['text'],lang,d.get('gender','female')))
    except Exception as e:
        print('Voice error',type(e).__name__);return dict(error='Please repeat or type the question.')
def tls():
    cert,key=generate_adhoc_ssl_pair('lughacare.local')
    pin=hashlib.sha256(cert.public_bytes(serialization.Encoding.DER)).hexdigest()[:16].upper()
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'server.pem'
        path.write_bytes(cert.public_bytes(serialization.Encoding.PEM)+key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
        ctx.load_cert_chain(path)
    return ctx,pin
def get_ip():
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        try:
            sock.connect(('192.0.2.1',80))
            ip=sock.getsockname()[0]
            if private(ip):return ip
        except OSError:pass
    return next((ip for ip in socket.gethostbyname_ex(socket.gethostname())[2] if private(ip) and not ip.startswith('127.')),None)
def load():
    from faster_whisper import WhisperModel
    for lang,name in [('ur','urdu'),('en','base')]:
        try:m.models[lang]=WhisperModel(name,device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
        except OSError:
            if lang=='ur':raise
            print('First launch: downloading English speech model...')
            m.models[lang]=WhisperModel(name,device='cpu',compute_type='int8',cpu_threads=4)
if __name__=='__main__':
    ip=sys.argv[1] if len(sys.argv)>1 else get_ip()
    if not ip or not private(ip):raise SystemExit('Connect to your phone hotspot and try again.')
    print('Loading speech models. Keep this window open.')
    load()
    ctx,pin=tls()
    server=make_server(ip,8844,app,threaded=True,ssl_context=ctx)
    import logging
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    print('\n  LUGHACARE  |  READY ON THIS WI-FI\n')
    print('  Laptop IP    ',ip)
    print('  Server ID    ',' '.join(pin[i:i+4] for i in range(0,16,4)))
    print('  Room PIN     ',m.room)
    print('\n  Enter the same details on both phones. Keep them private.')
    print('  Restart after changing Wi-Fi. Ctrl+C to stop.\n')
    visits.launch()
    server.serve_forever()
