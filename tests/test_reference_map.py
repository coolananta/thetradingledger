from datetime import date
from decimal import Decimal
import unittest
from engine.reference_map import align, build, split_chain, belongs

CIK=123
BASE='https://www.sec.gov/Archives/edgar/data/123/000000012326000001/'
SOURCE=BASE+'report.htm'
ACC='0000000123-26-000001'
def split(day,old,new=1,source=SOURCE):
    return dict(effective=day,old=old,new=new,source=source,proof='Explicit completed event in report.')
def term(id='r1',price=2.5,status='issued',source=SOURCE):
    return dict(id=id,price=price,status=status,kind='warrant',asof='2026-01-01',source=source,label='Reviewed historical term',reviewed_by='Reviewer',basis='Verified basis')
def basis(price='2.5',day='2026-01-01',unit='common share',source=SOURCE):
    return dict(price=price,basis_date=day,unit=unit,source=source)
def lead():
    return dict(accession=ACC,filed='2026-11-02',form='10-Q',url=BASE+'index.html',document=SOURCE,
                coverage='primary',terms=[dict(price='2.50',unit='share',kind='exercise price',excerpt='Warrant exercise price',match='exercise price')],
                topics=[dict(topic='Reverse split',excerpt='Proposed split mentioned')])
class ReferenceMapTests(unittest.TestCase):
    def test_split_math_and_no_double_adjust(self):
        chain=split_chain([split('2026-02-01',10),split('2026-04-01',5),split('2026-06-01',1,2)],CIK,date(2026,12,1))
        self.assertEqual(align(Decimal('2.5'),date(2026,1,1),chain)[:2],('62.5','25'))
        self.assertEqual(align(Decimal('62.5'),date(2026,6,1),chain)[:2],('62.5','1'))
        self.assertEqual(align(Decimal('25'),date(2026,2,1),chain)[:2],('62.5','2.5'))
    def test_future_and_conflict(self):
        chain=split_chain([split('2027-01-01',10),split('2026-02-01',5)],CIK,date(2026,12,1))
        self.assertEqual(len(chain),1)
        with self.assertRaises(ValueError): split_chain([split('2026-02-01',5),split('2026-02-01',10)],CIK,date(2026,12,1))
    def test_identity_validation(self):
        self.assertTrue(belongs(SOURCE,CIK))
        self.assertFalse(belongs(SOURCE,999))
        self.assertFalse(belongs(SOURCE.replace('www.sec.gov','www.sec.gov.example.com'),CIK))
        with self.assertRaises(ValueError): split_chain([split('2026-02-01',5,source=SOURCE.replace('/123/','/999/'))],CIK,date(2026,12,1))
    def test_distinct_instruments_same_price_no_historical_status_inference(self):
        cfg=dict(cik=CIK,splits=[split('2026-02-01',10)],bases={'r1':basis(),'r2':basis()},terms=[term('r2',status='potentially_issuable')])
        r=build('TEST',CIK,'2026-12-01T00:00:00Z',[lead()],[term()],cfg)
        self.assertEqual([x['display_price'] for x in r['mapped']],['25','25'])
        self.assertEqual({x['status'] for x in r['mapped']},{'issued','potentially_issuable'})
        self.assertEqual(r['leads'][0]['price'],'2.5')
        self.assertNotIn('status',r['leads'][0])
        self.assertEqual(len(r['split_leads']),1)
    def test_no_basis_noncommon_and_changing_review(self):
        rows=[term('r1'),term('r2',price=3),term('r3',price=5),term('r4',source=SOURCE.replace('/123/','/999/'))]
        cfg=dict(cik=CIK,splits=[split('2026-02-01',10)],bases={'r1':basis(unit='combined unit'),'r2':basis(price='2.5'),'r3':basis(price='5',day=None)})
        r=build('TEST',CIK,'2026-12-01T00:00:00Z',[lead()],rows,cfg)
        self.assertEqual(r['mapped'],[])
        self.assertEqual(len(r['other']),3)
        self.assertEqual(len(r['leads']),1)
    def test_cik_and_changing_source_stale_mapping(self):
        cfg=dict(cik=999,bases={'r1':basis()},splits=[split('2026-02-01',10)],terms=[term('r2')])
        result=build('TEST',CIK,'2026-12-01T00:00:00Z',[lead()],[term()],cfg)
        self.assertEqual(len(result['other']),1)
        self.assertEqual(result['mapped'],[])
        self.assertEqual(result['chain'],[])
    def test_repeated_lead_group_not_transaction_count(self):
        row=lead()
        result=build('TEST',CIK,'2026-12-01T00:00:00Z',[row,row],[],{})
        self.assertEqual(len(result['leads']),1)
        self.assertEqual(len(result['leads'][0]['sources']),1)
if __name__=='__main__':unittest.main()
