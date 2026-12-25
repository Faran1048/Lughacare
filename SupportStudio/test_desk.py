import tempfile, unittest, secrets
from pathlib import Path
import app,desk

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        desk.dbpath=str(Path(self.tmp.name)/'db')
        self.c=app.app.test_client()
        self.token=secrets.token_hex(16)
    def call(self,op,status=200,**data):
        r=self.c.post('/desk/api',json={'op':op,'shop':'salon','token':self.token,**data})
        self.assertEqual(r.status_code,status,r.data[:160])
        return r.json
    def test_pages(self):
        for path in ['/','/assistant']:
            self.assertEqual(self.c.get(path).status_code,200)
    def test_languages(self):
        for shop,t,lang,word in [('salon','بال کٹوانے کے کتنے پیسے ہیں؟','ur','1200'),('salon','Wie viel kostet ein Haarschnitt?','de','1200'),('repair','Laptop inspection price','en','1000'),('dental','دانتوں کی صفائی کتنے کی ہے؟','ur','3500'),('salon','aap kab khulte hain','ur','پیر'),('salon','Do you offer parking?','en','Free'),('salon','مجھے اپائنٹمنٹ چاہیے','ur','وقت')]:
            with self.subTest(t=t):
                v=self.call('ask',shop=shop,text=t)
                self.assertEqual(v['lang'],lang)
                self.assertIn(word,v['text'])
    def test_context(self):
        v=self.call('ask',text='facial')
        self.assertIn('2500',self.call('ask',text='how much?',context=v['service'])['text'])
        self.assertEqual(self.call('ask',text='hours',lang='ur')['lang'],'ur')
    def test_slots(self):
        slot=self.call('list')['slots'][0]
        details=dict(kind='booking',service=0,slot=slot)
        row=self.call('create',**details)['rows'][0]
        other=secrets.token_hex(16)
        self.call('create',409,**details,token=other)
        self.call('cancel',409,id=row['id'],token=other)
        self.call('update',password=desk.admin,state='confirmed',id=row['id'])
        self.assertEqual(self.call('list')['rows'][0]['state'],'confirmed')
        self.call('cancel',id=row['id'])
        self.call('create',**details,token=other)
    def test_staff(self):
        self.call('staff',403,password='wrong')
        self.assertEqual(self.call('ask',text='Do you sell sunglasses?')['intent'],'handoff')
        row=self.call('create',kind='question',text='Where is the manager?')['rows'][0]
        self.assertFalse(self.call('list',token=secrets.token_hex(16))['rows'])
        self.call('update',password=desk.admin,state='answered',id=row['id'],text='At reception')
        self.assertEqual(self.call('list')['rows'][0]['reply'],'At reception')
    def test_call(self):
        for i,lang in enumerate(['ur','en']):
            self.assertEqual(self.c.post('/join',json=dict(id=str(i),key=app.key,lang=lang)).status_code,200)
        self.assertEqual(self.c.post('/poll',json=dict(id='0',key=app.key,lang='ur')).json['peer'],'en')
        app.users.clear()
if __name__=='__main__':unittest.main()
