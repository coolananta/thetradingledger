import unittest
from datetime import date,timedelta
from engine.historical import archive,study,validated_bar
class HistoricalTests(unittest.TestCase):
    def test_archive_anchors_and_persistence(self):
        url='https://www.sec.gov/Archives/edgar/data/123/000000012326000001/a.htm'
        f={'accession':'0000000123-26-000001','filed':'2026-11-20','form':'10-Q','url':url}
        p={'ticker':'ABC','sec':{'cik':123,'filings':[f]},'reviewed_context':[{'date':'2026-08-01','category':'Reverse split','detail':'reported split','source':url}]}
        events=archive([p],[])
        self.assertEqual(events[0]['date'],'2026-11-20')
        self.assertEqual(archive([],events),events)
        self.assertEqual(archive([p],events),events)
    def test_window_and_missing(self):
        sessions=['2026-11-19','2026-11-20','2026-11-23','2026-11-24','2026-11-25','2026-11-27','2026-11-30']
        event={'id':'one','cik':1,'ticker':'A','group':'effect','date':'2026-11-20'}
        bars={(1,'A',d):{'open':10,'close':12} for d in sessions}
        bars.update({(0,'SPY',d):{'open':100,'close':101} for d in sessions})
        stats,rows=study([event],sessions,bars,sessions[-1])
        r=next(r for r in rows if r['horizon']==5)
        self.assertEqual(r['start'],'2026-11-23');self.assertEqual(r['end'],'2026-11-30');self.assertEqual(r['return_pct'],20);self.assertEqual(r['excess_pct'],19)
        self.assertIsNone(next(r for r in stats if r['group']=='effect' and r['horizon']==5)['median'])
        del bars[(1,'A','2026-11-24')]
        stats,rows=study([event],sessions,bars,sessions[-1])
        self.assertFalse(any(r['horizon']==5 for r in rows))
        self.assertEqual(next(r for r in stats if r['group']=='effect' and r['horizon']==5)['missing'],1)
    def test_overlap_and_same_day(self):
        sessions=['2026-11-18','2026-11-19','2026-11-20','2026-11-23','2026-11-24','2026-11-25','2026-11-27','2026-11-30']
        def ev(i,d):return {'id':str(i),'cik':1,'ticker':'A','group':'effect','date':d}
        bars={(1,'A',d):{'open':10,'close':11} for d in sessions}
        stats,_=study([ev(1,sessions[0]),ev(2,sessions[0]),ev(3,sessions[1])],sessions,bars,sessions[-1])
        s=next(r for r in stats if r['group']=='effect' and r['horizon']==5)
        self.assertEqual(s['eligible'],2);self.assertEqual(s['overlap'],1);self.assertEqual(s['n'],1)
    def test_sample_gate(self):
        sessions=['2026-11-19','2026-11-20','2026-11-23']
        events=[];bars={}
        for cik in range(1,11):
            events.append({'id':str(cik),'cik':cik,'ticker':'A','group':'effect','date':'2026-11-19'})
            bars[cik,'A','2026-11-20']={'open':10,'close':11}
        stats,_=study(events,sessions,bars,sessions[-1])
        r=next(r for r in stats if r['group']=='effect' and r['horizon']==1)
        self.assertTrue(r['sufficient']);self.assertEqual(r['median'],10);self.assertEqual(r['positive_pct'],100)
    def test_invalid_price(self):
        with self.assertRaises(ValueError):validated_bar({'open':1,'high':0.5,'low':0.2,'close':1})
