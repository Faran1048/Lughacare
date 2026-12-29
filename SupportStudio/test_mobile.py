import unittest
import mobile as m
class CallTest(unittest.TestCase):
    def setUp(self):
        m.users.clear()
        m.call=None
        self.c=m.app.test_client()
    def req(self,n,op,**data):
        return self.c.post('/api/'+op,headers={'X-Room':m.room,'X-Device':str(n)*32},json=data).get_json()
    def register(self,n,num):
        return self.req(n,'register',number=num,lang='ur' if n==1 else 'en',gender='male')
    def test_private(self):
        self.assertEqual(self.c.post('/api/poll',json={}).status_code,403)
        self.assertEqual(self.c.get('/desk.sqlite').status_code,404)
        self.assertEqual(self.c.get('/urdu/model.bin').status_code,404)
    def test_pair(self):
        self.register(1,'03000000001')
        self.assertIn('error',self.register(2,'03000000001'))
        dest=self.register(2,'03000000002')['number']
        self.assertIn('error',self.register(3,'03000000003'))
        key=self.req(1,'dial',number=dest)['id']
        self.assertEqual(self.req(2,'poll')['events'][0]['type'],'ring')
        self.assertEqual(self.req(2,'accept',id=key),{})
        self.assertEqual(self.req(1,'poll')['events'][0]['type'],'accepted')
        self.req(2,'relay',id=key,data={'out':'hello'})
        self.assertEqual(self.req(1,'poll')['events'][0]['data']['out'],'hello')
        self.req(1,'end',id=key)
        self.assertEqual(self.req(2,'poll')['events'][0]['type'],'ended')
        self.assertIn('error',self.req(1,'relay',id=key,data={}))
if __name__=='__main__':unittest.main()
