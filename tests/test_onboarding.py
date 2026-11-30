import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from engine.onboarding import discover, registry, parse
from engine import sec
class OnboardingTests(unittest.TestCase):
    def test_frontmatter_formats(self):
        for text in ('---\ntickers: ["ABCD", "EFGH"]\n---\n','---\ntickers:\n  - ABCD\n  - EFGH\n---\n','+++\ntickers=["ABCD","EFGH"]\n+++\n','{"tickers":["ABCD","EFGH"]}\n'):
            self.assertEqual(parse(text)[0]['tickers'],['ABCD','EFGH'])
    def test_discovery_and_filters(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/'2026-11-01-abcd.md').write_text('---\ntitle: Example\n---\nPrice $5.50; SEC ATM FDA',encoding='utf-8')
            (p/'2026-11-02-case-study.md').write_text('---\ntickers: ["EFGH","ABCD"]\n---\n$ZZZZ',encoding='utf-8')
            (p/'2026-11-03-other.md').write_text('---\ntitle: Example\n---\nI traded $IJKL. SEC ATM',encoding='utf-8')
            (p/'2026-11-04-draft.md').write_text('---\ndraft: true\ntickers: [DRAFT]\n---\n',encoding='utf-8')
            (p/'2027-01-01-future.md').write_text('---\ndate: 2027-01-01\ntickers: [FUTURE]\n---\n',encoding='utf-8')
            bundle=p/'2026-11-05-bundle';bundle.mkdir();(bundle/'index.md').write_text('---\ntickers: [MNOP]\n---\n')
            result,issues=discover(p,{'ABCD':{1}},'2026-11-30')
            self.assertEqual(set(result),{'ABCD','EFGH','IJKL','MNOP'})
            self.assertEqual(len(result['ABCD']),2);self.assertFalse(issues)
            self.assertEqual(result['MNOP'][0]['post'],'/posts/2026-11-05-bundle')
    def test_registry_conflicts(self):
        candidates={'ABCD':[],'EFGH':[],'MISS':[],'NEW':[]}
        x=registry(candidates,{'ABCD':{2},'EFGH':{3,4},'NEW':{9}}, {}, {'ABCD':1},[])['entries']
        self.assertEqual(x['ABCD']['status'],'identity_conflict')
        self.assertEqual(x['ABCD']['cik'],1)
        self.assertEqual(x['EFGH']['status'],'unresolved')
        self.assertEqual(x['MISS']['status'],'unresolved')
        self.assertEqual(x['NEW']['cik'],9)
    def test_new_post_ingestion_with_mock_sec(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'content/posts').mkdir(parents=True);(root/'data/sec').mkdir(parents=True)
            (root/'content/posts/2026-11-01-research.md').write_text('---\ntickers: [NEWX]\n---\n')
            (root/'data/watchlist.json').write_text('[]')
            class Client:
                def __init__(self,_):pass
                def js(self,url,*args):
                    if 'company_tickers' in url:return {'0':{'ticker':'NEWX','cik_str':123}}
                    if '/submissions/' in url:return {'cik':123,'tickers':['NEWX'],'name':'Mock issuer','filings':{'recent':{'form':['8-K'],'accessionNumber':['0000000123-26-000001'],'primaryDocument':['event.htm'],'filingDate':['2026-11-01'],'fileNumber':['001-123']}}}
                    return {'facts':{}}
            with patch.object(sec,'ROOT',root),patch.object(sec,'OUT',root/'data/sec'),patch.object(sec,'Client',Client),patch('sys.argv',['sec.py','--journal-only','--documents','0']):
                sec.main()
            snap=json.loads((root/'data/sec/newx.json').read_text())
            self.assertEqual(snap['cik'],123)
            self.assertEqual(len(snap['filings']),1)
            state=json.loads((root/'data/journal-universe.json').read_text())
            self.assertEqual(state['entries']['NEWX']['status'],'validated')
