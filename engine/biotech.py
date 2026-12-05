"""Conservative public-registry research; no price feed or inferred FDA dates."""
import datetime as dt
import json
import re
import time
import unicodedata
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
CT = "https://clinicaltrials.gov/api/v2/studies"
FDA = "https://api.fda.gov/drug/drugsfda.json"

def normalized(name):
    name = unicodedata.normalize("NFKD", name.casefold())
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in name if not unicodedata.combining(c))))

def sponsor_key(name):
    return re.sub(r" (inc|incorporated|ltd|limited|corp|corporation)$", "", normalized(name))

def date_value(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", value):
        return ""
    try:
        dt.date.fromisoformat((value + "-01-01")[:10] if len(value)==4 else value+"-01" if len(value)==7 else value)
    except ValueError:
        return ""
    return value

def trial_record(study, sponsor):
    p = study.get("protocolSection", {})
    i, s = p.get("identificationModule", {}), p.get("statusModule", {})
    lead = p.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("name", "")
    nct = i.get("nctId", "")
    if sponsor_key(lead) != sponsor_key(sponsor) or not re.fullmatch(r"NCT\d{8}",nct):
        return None
    primary = s.get("primaryCompletionDateStruct", {})
    return {"id":nct, "sponsor":lead, "title":i.get("briefTitle",""),
            "status":s.get("overallStatus","UNKNOWN"), "phases":p.get("designModule",{}).get("phases",[]),
            "primary_date":date_value(primary.get("date")), "primary_type":primary.get("type","UNKNOWN"),
            "updated":date_value(s.get("lastUpdatePostDateStruct",{}).get("date")),
            "url":"https://clinicaltrials.gov/study/"+nct}

def fda_records(record, sponsor):
    name, application = record.get("sponsor_name",""), record.get("application_number","")
    if sponsor_key(name)!=sponsor_key(sponsor) or not re.fullmatch(r"(NDA|BLA|ANDA)\d{6}", application):
        return []
    rows=[]
    for s in record.get("submissions",[]):
        raw=s.get("submission_status_date","")
        if s.get("submission_status")!="AP" or not re.fullmatch(r"\d{8}",raw):
            continue
        date=date_value(raw[:4]+"-"+raw[4:6]+"-"+raw[6:])
        if not date: continue
        rows.append({"application":application,"sponsor":name,"date":date,"type":s.get("submission_type",""),
                     "number":s.get("submission_number",""), "url":"https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo="+application[3:]})
    return rows

def fetch(url, params, allow_empty=False):
    for attempt in range(3):
        try:
            with urlopen(Request(url+"?"+urlencode(params),headers={"User-Agent":"TradingLedgerResearch/1.0 (https://thetradingledger.net)","Accept":"application/json"}),timeout=35) as r:
                return json.load(r)
        except HTTPError as exc:
            if allow_empty and exc.code==404:
                error=json.load(exc).get("error",{})
                if error.get("code")=="NOT_FOUND": return {"results":[],"meta":{"results":{"total":0}}}
            if exc.code not in (429,500,502,503,504) or attempt==2: raise
        except (TimeoutError,OSError):
            if attempt==2: raise
        time.sleep(2**attempt)

def collect(sponsor, fda_applications=()):
    trials, actions = {}, {}
    token=None
    for _ in range(20):
        params={"query.spons":sponsor_key(sponsor),"pageSize":100,"format":"json"}
        if token: params["pageToken"]=token
        data=fetch(CT,params)
        for study in data["studies"]:
            row=trial_record(study,sponsor)
            if row: trials[row["id"]]=row
        token=data.get("nextPageToken")
        if not token: break
    else: raise RuntimeError("ClinicalTrials pagination limit exceeded")
    for skip in range(0,2000,100):
        data=fetch(FDA,{"search":'sponsor_name:"'+sponsor_key(sponsor)+'"',"limit":100,"skip":skip},True)
        for record in data["results"]:
            for row in fda_records(record,sponsor):
                actions[(row["application"],row["type"],row["number"],row["date"])]=row
        if skip+100>=data["meta"]["results"]["total"]: break
    else: raise RuntimeError("FDA pagination limit exceeded")
    for alias in fda_applications:
        data=fetch(FDA,{"search":'application_number:"'+alias["application"]+'"',"limit":100},True)
        for record in data["results"]:
            if record.get("application_number") != alias["application"]: continue
            for row in fda_records(record,alias["sponsor"]):
                row["relationship_source"]=alias["relationship_source"]
                actions[(row["application"],row["type"],row["number"],row["date"])]=row
    return {"trials":sorted(trials.values(),key=lambda r:(r["primary_date"],r["id"]),reverse=True),
            "actions":sorted(actions.values(),key=lambda r:r["date"],reverse=True)}

def main():
    config=json.loads((ROOT/"data/biotech-config.json").read_text(encoding="utf-8"))
    target=ROOT/"data/biotech-snapshot.json"
    old=json.loads(target.read_text(encoding="utf-8"))
    version=fetch("https://clinicaltrials.gov/api/v2/version", {})["dataTimestamp"]
    def issuer(pair):
        ticker, item=pair
        sec=json.loads((ROOT/"data/sec"/(ticker.lower()+".json")).read_text(encoding="utf-8"))
        if str(sec["cik"])!=str(item["cik"]) or normalized(sec["company"])!=normalized(item["sponsor"]):
            raise RuntimeError("Issuer identity changed: "+ticker)
        print("Checking",ticker,flush=True)
        return ticker, collect(item["sponsor"],item.get("fda_applications",[]))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as pool:
        issuers=dict(pool.map(issuer, sorted(config.items())))
    if issuers==old.get("issuers") and old.get("checked_at") and old.get("clinical_data_timestamp"):
        return
    snapshot={"checked_at":dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),"clinical_data_timestamp":version,"issuers":issuers}
    temp=target.with_suffix(".tmp")
    temp.write_text(json.dumps(snapshot,indent=2,ensure_ascii=False)+"\n", encoding="utf-8")
    temp.replace(target)

if __name__=="__main__":
    main()
