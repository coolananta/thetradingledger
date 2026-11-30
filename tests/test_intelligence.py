import json, unittest
from engine.intelligence import evidence, FINANCING, CATALYST, filing_items, financials, parse_document
class IntelligenceTests(unittest.TestCase):
 def test_conditional(self):
  hits=evidence('The company entered into a non-binding letter of intent subject to stockholder approval.',CATALYST)
  self.assertTrue(any('Non-binding / conditional wording' in x['qualifiers'] for x in hits))
 def test_financing(self):
  hits=evidence('The company has warrants and an equity purchase agreement.',FINANCING)
  self.assertEqual({x['category'] for x in hits},{'Warrants','Equity line'})
  self.assertNotIn('shares',hits[0])
 def test_items(self):
  raw=json.dumps({'filings':{'recent':{'accessionNumber':['a'],'items':['1.01,3.02,9.01']}}}).encode()
  self.assertEqual([x['code'] for x in filing_items(raw)['a']],['1.01','3.02','9.01'])
 def test_empty_facts(self):
  self.assertIsNone(financials(b'{}',1)['runway_months'])
 def test_invalid_document(self):
  with self.assertRaises(ValueError):parse_document(b'error')
 def test_runway(self):
  def tag(rows):return {'units':{'USD':rows}}
  common={'end':'2026-09-30','filed':'2026-11-01','accn':'0000000001-26-000001','form':'10-Q'}
  raw=json.dumps({'facts':{'us-gaap':{'CashAndCashEquivalentsAtCarryingValue':tag([dict(common,val=100)]),'NetCashProvidedByUsedInOperatingActivities':tag([dict(common,val=-100,start='2026-07-01')])}}}).encode()
  self.assertEqual(financials(raw,1)['runway_months'],3.0)
