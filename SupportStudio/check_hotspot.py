"""End-to-end laptop test with two simulated Android clients. Use synthetic test speech only."""
import hotspot as h, mobile as m, time, threading, urllib3, ssl, base64, hashlib,json,io,wave,sys,os
from pathlib import Path
from werkzeug.serving import make_server
from cryptography.hazmat.primitives import serialization
from cryptography import x509
import asyncio
import logging
logging.getLogger('werkzeug').setLevel(logging.ERROR)
h.load()
ctx,pin=h.tls()
address=h.get_ip()
server=make_server(address,0,h.app,threaded=True,ssl_context=ctx)
threading.Thread(target=server.serve_forever,daemon=True).start()
port=server.server_address[1]
certificate=ssl.get_server_certificate((address,port))
digest=hashlib.sha256(ssl.PEM_cert_to_DER_cert(certificate)).hexdigest()
assert digest.upper().startswith(pin)
client=urllib3.HTTPSConnectionPool(address,port,assert_fingerprint=digest,cert_reqs=ssl.CERT_NONE,timeout=40)
def req(user,op,**d):
    r=client.request('POST','/api/'+op,headers={'X-Room':m.room,'X-Device':str(user)*32,'Content-Type':'application/json'},body=json.dumps(d).encode(),retries=False)
    assert r.status==200,(op,r.status)
    obj=json.loads(r.data)
    assert 'error' not in obj,obj
    return obj
def audio(lang):
    return base64.b64encode(Path('mobile-tests/'+lang+'.wav').read_bytes()).decode()
for i,l in enumerate(['ur','en'],1):
    assert req(i,'hello')['connected']
    req(i,'register',number='0300000000'+str(i),lang=l,gender='female')
cid=req(1,'dial',number='+923000000002')['id']
assert req(2,'poll')['events'][0]['type']=='ring'
req(2,'accept',id=cid)
assert req(1,'poll')['events'][0]['type']=='accepted'
for i,l in enumerate(['ur','en'],1):
    result=req(i,'turn',id=cid,android=True,audio=audio(l))
    for _ in range(85):
        time.sleep(.5)
        reply=req(i,'poll',ticket=result['ticket']).get('result')
        if reply:break
    assert reply and 'out' in reply,reply
    incoming=req(3-i,'poll')['events'][0]['data']
    assert incoming['out']==reply['out']
    print('Audio test',l,incoming['original'],incoming['out'],len(incoming['audio']))
req(1,'leave')
assert req(2,'poll')['events'][0]['type']=='ended'
v=req(2,'assistant',audio=audio('ur'),lang='ur',shop='salon')
print('Assistant',v['source'],v['original'],v['out'],len(v['audio']))
for k in [1,43,79,91,118,156]:
    raw=m.synth(h.guide.rows[k][0],'ur','female')
    if not raw:
        print('No synthetic fixture available',k)
        continue
    import av
    stream=av.open(io.BytesIO(base64.b64decode(raw)))
    res=av.AudioResampler(format='s16',rate=16000,layout='mono')
    pcm=b''.join(f.to_ndarray().tobytes() for frame in stream.decode(audio=0) for f in res.resample(frame))
    buffer=io.BytesIO()
    with wave.open(buffer,'wb') as f:
        f.setparams((1,2,16000,0,'NONE','NONE'));f.writeframes(bytes(8000)+pcm+bytes(30000))
    t=m.transcript(dict(audio=base64.b64encode(buffer.getvalue()).decode()),'ur')
    print('Guide voice',k,t,h.guide.match(t,'ur'))
server.shutdown()

