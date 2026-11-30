import json, unittest
from engine.profile import series, research
class ProfileTests(unittest.TestCase):
    def fact(self,val,end='2026-09-30',filed='2026-11-01',start=None):
        r={'val':val,'end':end,'filed':filed,'accn':'0000000001-26-000001','form':'10-Q'}
        if start:r['start']=start
        return r
    def series(self,tags):
        return series(json.dumps({'facts':{'us-gaap':{k:{'units':{'USD':v}} for k,v in tags.items()}}}).encode(),1)
    def test_conflicting_same_filing_excluded(self):
        self.assertNotIn('cash',self.series({'CashAndCashEquivalentsAtCarryingValue':[self.fact(100),self.fact(200)]}))
    def test_flow_duration_matches(self):
        s=self.series({'NetCashProvidedByUsedInOperatingActivities':[self.fact(-50,start='2026-01-01'),self.fact(-10,start='2026-07-01'),self.fact(-80,end='2025-09-30',filed='2025-11-01',start='2025-01-01')]})
        hist=s['operating']['history']
        self.assertEqual(len(hist),2)
        self.assertTrue(all(x['days']>=270 for x in hist))
    def test_source_link_and_calculations(self):
        f=self.series({'CashAndCashEquivalentsAtCarryingValue':[self.fact(100)],'NetCashProvidedByUsedInOperatingActivities':[self.fact(-100,start='2026-07-01')],'AssetsCurrent':[self.fact(200)],'LiabilitiesCurrent':[self.fact(150)]})
        s={'cik':1,'checked_at':'2026-11-01','filings':[]}
        p=research(s,{},f)
        self.assertEqual(p['metrics']['runway']['value'],3)
        self.assertEqual(p['metrics']['working_capital']['value'],50)
        self.assertEqual(p['metrics']['cash_liability_ratio']['value'],.67)
        self.assertTrue(p['metrics']['runway']['sources'][0].startswith('https://www.sec.gov/Archives/edgar/data/1/'))
    def test_mismatched_issuer_and_period(self):
        f=self.series({'CashAndCashEquivalentsAtCarryingValue':[self.fact(100)],'NetCashProvidedByUsedInOperatingActivities':[self.fact(-100,end='2026-06-30',start='2026-01-01')]})
        p=research({'cik':1,'checked_at':'2026-11-01','filings':[]},{'cik':2,'documents':[{'accession':'a'}]},f)
        self.assertNotIn('runway',p['metrics'])
        self.assertEqual(p['document_count'],0)
    def test_evidence_dedup_and_no_inferred_terms(self):
        doc={'accession':'a','filed':'2026-11-01','form':'8-K','document':'https://www.sec.gov/test','financing':[{'category':'Warrants','excerpt':'Warrants mentioned'},{'category':'Warrants','excerpt':'Warrants mentioned'}]}
        p=research({'cik':1,'checked_at':'2026-11-01','filings':[doc]},{'cik':1,'documents':[doc]}, {})
        self.assertEqual(len(p['evidence']),1)
        self.assertEqual(len(p['evidence'][0]['hits']),1)
        self.assertNotIn('shares',p['evidence'][0])
