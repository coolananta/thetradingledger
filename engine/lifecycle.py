"""Dated registration-file event reconciliation; never infer active selling capacity."""
from datetime import date

REGISTRATION={'S-1','S-3','F-1','F-3'}
def registration_timelines(rows):
    # Only file-number-specific events. Missing file numbers cannot be joined safely.
    groups={}
    for row in rows:
        form=row['form']; number=row.get('file_number') or ''
        if not number.startswith('333-'):continue
        if form.removesuffix('/A') not in REGISTRATION|{'EFFECT','RW','POS AM'} and not form.startswith('424B'):continue
        date.fromisoformat(row['filed'])
        groups.setdefault(number,[]).append({k:row[k] for k in ('form','filed','accession','url')})
    result=[]
    for number,events in groups.items():
        # Day-level ordering is all the available metadata establishes. Same-day conflicting events stay ambiguous.
        events=sorted({e['accession']:e for e in events}.values(),key=lambda e:(e['filed'],e['accession']))
        registrations=[e for e in events if e['form'].removesuffix('/A') in REGISTRATION]
        effects=[e for e in events if e['form']=='EFFECT']
        withdrawals=[e for e in events if e['form']=='RW']
        status='No registration or effectiveness notice in captured window'
        if registrations:status='Registration filing observed; effectiveness not established'
        if effects:status='Effectiveness notice observed; current applicability unverified'
        if withdrawals:status='Withdrawal request observed; outcome unverified'
        if effects and withdrawals and max(e['filed'] for e in effects)>max(e['filed'] for e in withdrawals):
            status='Effectiveness and withdrawal records observed; sequence requires review'
        result.append({'file_number':number,'status':status,'latest_date':events[-1]['filed'],'events':events})
    return sorted(result,key=lambda r:(r['latest_date'],r['file_number']),reverse=True)
