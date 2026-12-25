import app,requests
c=app.app.test_client()
def call(i,a,t=''):
    return c.post('/'+a,json=dict(key=app.key,id=i,lang=['ur','en'][i],text=t)).json
for i in range(2): print(call(i,'join'))
for i,t in enumerate(['آپ کیسے ہیں؟','When will my order arrive?']):
    print(call(i,'send',t))
    print('Audio length', [len(m['audio']) for m in call(1-i,'poll')['messages']])

