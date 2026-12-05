import unittest
from datetime import date
from engine.supply import build,source_ok
class SupplyTests(unittest.TestCase):
    def setUp(self):
        self.source='https://www.sec.gov/Archives/edgar/data/123/000000012326000001/test.htm'
        source=self.source
        self.p={'ticker':'ABC','sec':{'cik':123,'filings':[{'form':'EFFECT','filed':'2026-11-25','url':source,'file_number':'333-123','accession':'A'},{'form':'424B5','filed':'2026-11-24','url':source,'accession':'B'}],'shares_history':[{'asof':'2026-10-01','shares':100,'url':source},{'asof':'2026-11-01','shares':50,'url':source}]},'reviewed_financing':[{'id':'w1','kind':'warrant','label':'Proposed warrant','status':'proposed','basis':'Historical','asof':'2026-11-25','source':source,'price':3}],'reviewed_context':[]}
        self.intel={'ABC':{'cik':123,'documents':[{'accession':'A','filed':'2026-11-25','document':source,'financing':[{'category':'Warrants','excerpt':'warrants mentioned'},{'category':'Warrants','excerpt':'duplicate'}]}]}}
    def test_separate_verified_and_leads(self):
        d=build([self.p],self.intel,date(2026,12,4))
        self.assertEqual(d['warrants']['count'],2)
        self.assertEqual(d['warrants']['verified'],1)
        self.assertFalse(d['warrants']['indexable'])
        self.assertEqual(d['warrants']['rows'][0]['price'],3)
        self.assertNotIn('price',d['warrants']['rows'][1])
        self.assertEqual(d['effect']['rows'][0]['evidence'],'Filing metadata')
        self.assertEqual(d['share-expansion']['rows'][0]['change'],-50)
        self.assertEqual(d['share-expansion']['rows'][0]['previous_source'],self.source)
    def test_identity_and_source(self):
        self.assertFalse(source_ok(self.source,124))
        self.intel['ABC']['cik']=124
        d=build([self.p],self.intel,date(2026,12,4))
        self.assertEqual(d['warrants']['count'],1)
    def test_no_leads_indexing(self):
        d=build([self.p]*9,self.intel,date(2026,12,4))
        self.assertEqual(d['effect']['count'],1)
        self.assertFalse(d['effect']['indexable'])
