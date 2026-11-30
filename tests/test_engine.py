import unittest
from decimal import Decimal
from engine.sec import extract, shares, filing_rows, relevant
from engine.lifecycle import registration_timelines
from engine.analytics import scenario, split_adjust, review_reference
class EngineTests(unittest.TestCase):
 def test_extract(self):
  found=extract('<p>We entered an equity purchase agreement for $15 million.</p><script>reverse stock split</script>')
  self.assertEqual(found[0]['type'],'Equity line');self.assertEqual(found[0]['status'],'unreviewed')
  self.assertIn('$15 million',found[0]['amount_candidates'])
  self.assertFalse(any(x['type']=='Reverse split' for x in found))
 def test_shares(self):
  rows=[dict(end='2026-01-01',filed='2026-02-01',val=100,form='10-Q',accn='x'),dict(end='2026-01-01',filed='2026-02-02',val=110,form='10-Q/A',accn='y')]
  data={'facts':{'dei':{'EntityCommonStockSharesOutstanding':{'units':{'shares':rows}}}}}
  self.assertEqual(shares(data)[0]['shares'],110)
  rows.append(dict(rows[-1],val=120));self.assertEqual(shares(data),[])
 def test_effect_notice(self):
  sub={'cik':'123','filings':{'recent':{'form':['S-1','EFFECT'],'accessionNumber':['0000000123-26-000001','0000000123-26-000002'],'primaryDocument':['file.htm','effect.xml'],'filingDate':['2026-01-01','2026-01-05'],'fileNumber':['333-1','333-1']}}}
  rows=filing_rows(sub);self.assertIn('effect_notice',rows[1])
  sub['filings']['recent']['fileNumber'][1]='333-2';self.assertNotIn('effect_notice',filing_rows(sub)[1])
 def test_lifecycle(self):
  rows=[dict(form='S-1',file_number='333-1',filed='2026-01-01',accession='a',url='https://www.sec.gov/a'),dict(form='EFFECT',file_number='333-2',filed='2026-01-03',accession='b',url='https://www.sec.gov/b')]
  groups={x['file_number']:x for x in registration_timelines(rows)}
  self.assertIn('not established',groups['333-1']['status'])
  self.assertIn('unverified',groups['333-2']['status'])
  rows.append(dict(form='RW',file_number='333-2',filed='2026-01-04',accession='c',url='https://www.sec.gov/c'))
  self.assertIn('Withdrawal request',registration_timelines(rows)[0]['status'])
 def test_scenario(self):
  self.assertEqual(scenario(100,100),{'post_shares':200,'share_expansion_pct':100.0,'existing_holder_dilution_pct':50.0})
  with self.assertRaises(ValueError):scenario(0,100)
 def test_split(self):
  self.assertEqual(split_adjust('.31',3000,30),(Decimal('9.30'),Decimal(100)))
 def test_review(self):
  with self.assertRaises(ValueError):review_reference({'kind':'ATM'})
if __name__=='__main__':unittest.main()
