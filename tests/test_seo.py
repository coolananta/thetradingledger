import unittest
from engine.seo import stock_indexable, apply_stock_policy
class SeoTests(unittest.TestCase):
    def setUp(self):
        self.meta={'sec':{'shares_history':[{},{}],'filings':[{}, {}, {}]},
                   'reviewed_financing':[{'source':'https://www.sec.gov/example','reviewed_by':'Reviewer','basis':'Dated disclosed price','status':'proposed','price':2.0}]}
    def test_eligible(self):
        self.assertTrue(stock_indexable(self.meta))
        self.assertFalse(apply_stock_policy(self.meta)['seo_noindex'])
    def test_metadata_only(self):
        self.meta['reviewed_financing']=[]
        self.assertTrue(apply_stock_policy(self.meta)['seo_noindex'])
    def test_missing_facts(self):
        self.meta['sec']['shares_history']=[]
        self.assertFalse(stock_indexable(self.meta))
    def test_no_numeric_or_unknown_status(self):
        self.meta['reviewed_financing'][0].pop('price')
        self.assertFalse(stock_indexable(self.meta))
        self.meta['reviewed_financing'][0].update(price=2,status='unknown')
        self.assertFalse(stock_indexable(self.meta))
