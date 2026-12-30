import unittest,tempfile,os,io,wave,base64,concurrent.futures
from pathlib import Path
import numpy as np
import visits,desk,hotspot as h,mobile,guide

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        old=desk.dbpath
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(setattr,desk,'dbpath',old)
        desk.dbpath=str(Path(self.tmp.name)/'test.db')
        self.c=h.app.test_client()
        self.staff=visits.admin_app.test_client()
    def call(self,user='a',**d):
        return self.c.post('/api/visits',json={'shop':'dental',**d},headers={'X-Room':mobile.room,'X-Device':user*32}).json
    def test_reservation(self):
        slot=self.call()['times'][0]
        d=dict(action='book',seat=1,service=1,slot=slot)
        v=self.call(**d)['visits'][0]
        self.assertFalse(self.call('b')['visits'])
        self.assertIn('error',self.call('b',**d))
        self.assertIn('error',self.call('b',action='cancel',ref=v['ref']))
        self.assertEqual(self.staff.post('/staff',json={'password':'wrong'}).status_code,403)
        self.assertEqual(self.staff.post('/staff',json={'password':desk.admin}).json['visits'][0]['ref'],v['ref'])
        b=self.call('b',**{**d,'seat':2})
        self.assertIn('error',self.call(**{**d,'seat':2,'action':'move','ref':v['ref']}))
        self.assertIsNone(self.call()['visits'][0]['cancelled'])
        new=self.call(**{**d,'seat':0,'action':'move','ref':v['ref']})
        self.assertTrue(new['released'])
        self.assertEqual(len(new['occupied']),2)
        self.assertTrue(self.call('b',action='cancel',ref=b['visits'][0]['ref'])['released'])
        self.assertFalse(self.call('c')['visits'])
    def test_contention(self):
        d=dict(shop='dental',slot=self.call()['times'][0],seat=0,service=0,action='book')
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            v=list(pool.map(lambda u:visits.schedule(d,u),['a','b']))
        self.assertEqual(sum('error' in x for x in v),1)
    def test_intents(self):
        for k,i in [(1,'schedule'),(24,'visits'),(61,'visits'),(76,'location'),(82,'location'),(8,'schedule')]:
            for j,l in enumerate(('ur','en')):
                self.assertEqual(visits.action_reply(guide.rows[k][j],l,'dental','test')['intent'],i)
    def test_noise(self):
        for gap in [16000,3200,1000]:
            data=np.zeros(48000,dtype='<i2')
            for start in range(0,len(data)-200,gap):data[start:start+100]=30000
            stream=io.BytesIO()
            with wave.open(stream,'wb') as f:
                f.setparams((1,2,16000,0,'NONE','NONE'));f.writeframes(data.tobytes())
            import speech_gate
            self.assertEqual(speech_gate.recognize(None,io.BytesIO(stream.getvalue()),'ur'),'')
if __name__=='__main__':unittest.main()
