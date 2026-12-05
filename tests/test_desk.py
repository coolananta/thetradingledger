import unittest
from datetime import date
from engine.desk import activity
class DeskTest(unittest.TestCase):
    def test_dedupe_by_filing_and_cik(self):
        base=dict(cik=1,ticker='ABC',date='2026-11-30',accession='a',id='a:registration',group='registration',source='https://www.sec.gov/Archives/edgar/data/1/123/file.htm')
        rows=[base,dict(base,id='a:effect',group='effect'),dict(base,cik=2),dict(base,id='future',date='2026-12-30'),dict(base,id='bad',source='https://bad.test')]
        r=activity({'sec':{'cik':1}},rows,date(2026,12,4))
        self.assertEqual(r['counts'],{'30':1,'90':1,'365':1})
        self.assertEqual(r['months'],[{'month':'2026-11','count':1}])
        self.assertEqual(r['records'],2)
    def test_empty(self):
        self.assertIsNone(activity({},[],date(2026,12,4))['latest'])
