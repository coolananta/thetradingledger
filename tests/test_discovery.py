import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from engine import sec
from engine.discovery import scan,plan,index_rows,load_config,scan_submissions

DAY=date(2026,11,30)
CONFIG={'enabled':True,'target_issuers':250,'new_per_run':10,'refresh_per_run':2,'manual_per_run':20,'lookback_days':3}
def event(score=5):return {'score':score,'latest':'2026-11-27','forms':{'S-1'}}
def snapshot(t,cik,checked='2026-11-01'):return {'ticker':t,'cik':cik,'checked_at':checked}
class DiscoveryTests(unittest.TestCase):
    def test_parser(self):
        raw=b'CIK|Company Name|Form Type|Date Filed|Filename\n123|Example|S-1|2026-11-27|edgar/data/123/0000000123-26-000001.txt\n234|Example|4|2026-11-27|edgar/data/234/0000000234-26-000001.txt\n'
        self.assertEqual(list(index_rows(raw,date(2026,11,27))),[(123,'S-1','2026-11-27')])
    def test_batch_limits_and_cik_dedup(self):
        lookup={'AAA':{1},'BBB':{2},'NEW':{3},'OTHER':{4},'ALIAS':{4},'AMBIG':{5,6},'LOW':{7},'WAIT':{8}}
        snaps={'AAA':snapshot('AAA',1),'BBB':snapshot('BBB',2,'2026-11-29')}
        auto,refresh=plan(lookup,snaps,{2:event(),3:event(),4:event(),5:event(),7:event(1),8:event()}, {'WAIT':{'cik':8,'retry_after':'2026-12-05'}},DAY,{**CONFIG,'target_issuers':3})
        self.assertEqual([t for t,_,_ in auto],['NEW'])
        self.assertEqual(refresh,['AAA','BBB'])
        self.assertEqual(plan(lookup,snaps,{3:event()}, {},DAY,{**CONFIG,'target_issuers':2})[0],[])
    def test_scan_and_holidays(self):
        class C:
            def get(self,url,*args):
                if '20261127' not in url:raise HTTPError(url,404,'missing',{},None)
                return b'123|Example|424B5|2026-11-27|edgar/data/123/0000000123-26-000001.txt'
        self.assertEqual(scan(C(),DAY,5)[123]['score'],5)
    def test_independent_acquisition(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'data/sec').mkdir(parents=True);(root/'content/posts').mkdir(parents=True)
            (root/'data/watchlist.json').write_text('[]')
            (root/'data/discovery-config.json').write_text(json.dumps(CONFIG))
            class C:
                def __init__(self,_):pass
                def get(self,url,*args):
                    return b'123|Example|S-1|2026-11-27|edgar/data/123/0000000123-26-000001.txt'
                def js(self,url,*args):
                    if 'company_tickers' in url:return {'0':{'ticker':'NEWX','cik_str':123}}
                    if '/submissions/' in url:
                        return {'cik':123,'name':'Mock issuer','tickers':['NEWX'],'exchanges':['Nasdaq'],'sic':'2834','filings':{'recent':{'form':['S-1','8-K','10-Q'],'accessionNumber':['0000000123-26-000001','0000000123-26-000002','0000000123-26-000003'],'primaryDocument':['a.htm']*3,'filingDate':['2026-11-27','2026-11-20','2026-11-15'],'fileNumber':['']*3}}}
                    return {'facts':{'dei':{'EntityCommonStockSharesOutstanding':{'units':{'shares':[{'form':'10-Q','end':'2026-09-30','filed':'2026-11-15','accn':'0000000123-26-000003','val':100},{'form':'10-Q','end':'2026-06-30','filed':'2026-08-15','accn':'0000000123-26-000004','val':80}]}}}}}
            selection=root/'selected.json'
            with patch.object(sec,'ROOT',root),patch.object(sec,'OUT',root/'data/sec'),patch.object(sec,'Client',C),patch('engine.discovery.scan',return_value={123:event()}),patch('sys.argv',['sec.py','--expand','--documents','0','--selection',str(selection)]):
                sec.main()
            self.assertEqual(json.loads(selection.read_text()),['NEWX'])
            self.assertEqual(json.loads((root/'data/sec/newx.json').read_text())['cik'],123)
            self.assertEqual(json.loads((root/'data/discovery-state.json').read_text())['new_issuers'],1)

    def test_submissions_fallback_rotates_and_filters(self):
        class C:
            def __init__(self):self.calls=[]
            def js(self,url):
                cik=int(url.rsplit('CIK',1)[1].split('.')[0]);self.calls.append(cik)
                ticker={1:'ALPHA',2:'BETA',3:'GAMMA',4:'OMEGA'}[cik]
                return {'cik':cik,'tickers':[ticker],'exchanges':['Nasdaq' if cik!=3 else 'OTC'],
                        'filings':{'recent':{'form':['S-1','8-K'],'filingDate':['2026-11-27','2026-11-29']}}}
        lookup={'ALPHA':{1},'BETA':{2},'GAMMA':{3},'OMEGA':{4}}
        c=C()
        events,stats=scan_submissions(c,DAY,7,lookup,{}, {},'ALPHA',2)
        self.assertEqual(c.calls,[2,3])
        self.assertEqual(set(events),{2})
        self.assertEqual(stats['cursor'],'GAMMA')
        events,stats=scan_submissions(c,DAY,7,lookup,{}, {},stats['cursor'],2)
        self.assertEqual(c.calls[-2:],[4,1])
        self.assertEqual(set(events),{1,4})

    def test_submissions_stops_on_denial(self):
        class C:
            def js(self,url):raise HTTPError(url,403,'Forbidden',{},None)
        events,stats=scan_submissions(C(),DAY,7,{'AAA':{1},'BBB':{2}},{},{},budget=60)
        self.assertEqual(events,{})
        self.assertEqual(stats['checked'],1)
        self.assertTrue(stats['stopped'])

    def test_archive_403_fallback_onboards_and_persists_diagnostics(self):
        from datetime import datetime,timezone,timedelta
        today=datetime.now(timezone.utc).date()
        filed=(today-timedelta(days=1)).isoformat()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'data/sec').mkdir(parents=True);(root/'content/posts').mkdir(parents=True)
            (root/'data/watchlist.json').write_text('[]',encoding='utf-8')
            (root/'data/discovery-config.json').write_text(json.dumps(CONFIG),encoding='utf-8')
            class C:
                def __init__(self,_):pass
                def get(self,url,*args):raise HTTPError(url,403,'Forbidden',{},None)
                def js(self,url,*args):
                    if 'company_tickers' in url:return {'0':{'ticker':'NEWX','cik_str':123}}
                    if '/submissions/' in url:
                        return {'cik':123,'name':'Mock issuer','tickers':['NEWX'],'exchanges':['Nasdaq'],'sic':'2834','filings':{'recent':{'form':['S-1','8-K','10-Q'],'accessionNumber':['0000000123-26-000001','0000000123-26-000002','0000000123-26-000003'],'primaryDocument':['a.htm']*3,'filingDate':[filed,filed,filed],'fileNumber':['']*3}}}
                    return {'facts':{'dei':{'EntityCommonStockSharesOutstanding':{'units':{'shares':[{'form':'10-Q','end':'2026-09-30','filed':filed,'accn':'0000000123-26-000003','val':100},{'form':'10-Q','end':'2026-06-30','filed':filed,'accn':'0000000123-26-000004','val':80}]}}}}}
            with patch.object(sec,'ROOT',root),patch.object(sec,'OUT',root/'data/sec'),patch.object(sec,'Client',C),patch('sys.argv',['sec.py','--expand','--documents','0','--selection',str(root/'selected.json')]):
                sec.main()
            state=json.loads((root/'data/discovery-state.json').read_text(encoding='utf-8'))
            self.assertEqual(state['discovery_source'],'submissions_api')
            self.assertIn('403',state['discovery_error'])
            self.assertEqual(state['new_issuers'],1)
            self.assertEqual(state['submissions_fallback']['matched'],1)
            self.assertTrue((root/'data/sec/newx.json').exists())
