import unittest,tempfile,json,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import update,review
class PipelineTests(unittest.TestCase):
 def test_dedupe_failure_isolation_and_personal_protection(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);(root/'data').mkdir();(root/'sources.json').write_text(json.dumps([{'name':'ok','enabled':True},{'name':'bad','enabled':True}]))
   personal=root/'personal.json';personal.write_text('{"note":"keep"}')
   content=root/'data/content.json';content.write_text('[]')
   def fixture(s):
    if s['name']=='bad':raise ValueError('simulated failure')
    return iter([{'url':'https://example.com/a?utm_source=x','title':'真实测试夹具','summary':'test'},{'url':'https://example.com/a','title':'duplicate'}])
   with patch.object(update,'discover',fixture):
    first=update.run(root);second=update.run(root)
   self.assertEqual(first['added'],1);self.assertEqual(second['added'],0)
   self.assertEqual(first['status'],'部分失败');self.assertEqual(content.read_text(),'[]');self.assertEqual(personal.read_text(),'{"note":"keep"}')
   self.assertEqual(len(json.loads((root/'data/logs.json').read_text())),2)
 def test_database(self):
  db=json.loads((Path(__file__).resolve().parents[1]/'data/content.json').read_text())
  self.assertGreaterEqual(len(db),30);self.assertEqual(len({x['id'] for x in db}),len(db))
  for x in db:
   review.validate(x);self.assertTrue(x['images']);self.assertTrue(x['verification'])
 def test_tracking_normalization(self):
  self.assertEqual(update.canonical('https://example.com/a/?utm_source=x#z'),'https://example.com/a')
if __name__=='__main__':unittest.main()
