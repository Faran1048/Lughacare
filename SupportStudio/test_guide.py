import unittest,guide,desk
class TestGuide(unittest.TestCase):
 def test_all(self):
    self.assertEqual(len(guide.rows),201)
    for k,row in guide.rows.items():
        for i,l in enumerate(['ur','en']):
            prompt=row[i]
            self.assertEqual(guide.match(prompt,l),(k,1))
            self.assertEqual(guide.phrase(prompt,l,['en','ur'][i]),row[1-i])
            for shop in desk.shops.values():
                v=guide.reply(prompt,l,shop)
                self.assertTrue(v['text'],k)
                self.assertEqual(v['lang'],l)
 def test_unrelated(self):
    self.assertIsNone(guide.reply('What is the weather in London?','en',desk.shops['salon']))
if __name__=='__main__':unittest.main()
