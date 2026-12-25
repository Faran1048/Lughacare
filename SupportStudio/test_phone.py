import asyncio, base64, hmac, hashlib
from aiohttp.test_utils import TestServer, TestClient
from phone import Bridge, encode, speech, web

async def check():
    origin='https://example.org'
    b=Bridge(origin,'demo','secret',['ur','en'],['female','male'],[])
    app=web.Application()
    app.router.add_get('/{path}',b.websocket)
    async with TestClient(TestServer(app)) as client:
        assert (await client.get(b.paths[0])).status==403
        peers=[]
        for i,path in enumerate(b.paths):
            sig=base64.b64encode(hmac.digest(b'secret',(origin+path).encode(),hashlib.sha1)).decode()
            ws=await client.ws_connect(path,headers={'X-Twilio-Signature':sig})
            peers.append(ws)
            await ws.send_json(dict(event='start',start=dict(accountSid='demo',streamSid=str(i))))
        samples=[]
        async def capture(i,data):samples.append((i,len(data)));b.busy=False
        b.relay=capture
        async def talk(ws):
            for raw in [b'\x90'*3200,b'\xff'*7200]:
                await ws.send_json(dict(event='media',media=dict(payload=base64.b64encode(raw).decode())))
        for ws in peers:
            await talk(ws)
            await ws.send_json(dict(event='dtmf',dtmf=dict(digit='1')))
        for ws in peers:
            assert (await ws.receive_json(timeout=3))['event']=='media'
            assert (await ws.receive_json(timeout=3))['event']=='mark'
        assert not samples
        for ws in peers:
            await talk(ws)
            await asyncio.sleep(.1)
        assert [x[0] for x in samples]==[0,1]
        await peers[0].close()
        await asyncio.wait_for(b.end.wait(),2)
        await peers[1].close()
        print('Signature rejection, consent gate, both directions and disconnect passed.')
if __name__=='__main__':asyncio.run(check())
