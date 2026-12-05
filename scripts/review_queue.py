"""Export human review leads; this does not alter public data."""
import csv,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
rows=[]
for file in sorted((root/'.sec-review').glob('*.json')):
 for item in json.loads(file.read_text(encoding="utf-8")):
  rows.append(dict(ticker=file.stem.upper(),**item))
out=root/'.sec-review'/'review.csv';out.parent.mkdir(exist_ok=True)
fields=['ticker','filed','type','status','amount_candidates','excerpt','accession','url']
with out.open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader()
 for row in rows:
  row['amount_candidates']='; '.join(row.get('amount_candidates',[]))
  row['status']='unreviewed'
  # Defend against formulas when opening in Excel.
  w.writerow({k:("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for k,v in row.items()})
print(f'{len(rows)} leads exported to {out.relative_to(root)}')
