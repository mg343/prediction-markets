# Step: Rounds 2-3: county count snapshots, the series every later comparison is built on. Writes probe2/civicapi/snap_<id>/ and series_<id>.csv. Status: data.  Index: SCRIPTS.md
"""Download every civicAPI history snapshot for a race id; write raw JSON + tidy county CSV."""
import json,sys,time,os,csv,urllib.request,urllib.parse,urllib.error
B="https://civicapi.org/api/v2/race"
def get(u):
    for i in range(5):
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"research-testbed"}),timeout=60); return r.status,r.read(),dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code==429: time.sleep(2*(i+1)); continue
            return e.code,e.read(),dict(e.headers)
    return 429,b'',{}
rid=sys.argv[1]; out=f"probe2/civicapi/snap_{rid}"; os.makedirs(out,exist_ok=True)
ts=sorted(json.loads(get(f"{B}/{rid}/history")[1])["timestamps"])
t0=time.time(); codes={}; rows=[]; hdr=None
for t in ts:
    fn=f"{out}/{t.replace(':','-')}.json"
    if not os.path.exists(fn):
        c,b,h=get(f"{B}/{rid}/history/{urllib.parse.quote(t)}"); codes[c]=codes.get(c,0)+1; hdr=hdr or h
        if c!=200: continue
        open(fn,"wb").write(b)
    d=json.load(open(fn)); d=d.get("data",d); lu=d.get("last_updated")
    rr=d.get("region_results") or {}
    for reg in (rr.values() if isinstance(rr,dict) else rr):
        for cnd in reg.get("candidates",[]):
            rows.append([t,lu,reg.get("name"),reg.get("fips"),reg.get("type"),reg.get("percent_reporting"),cnd.get("name"),cnd.get("party"),cnd.get("votes")])
    for cnd in d.get("candidates",[]):
        rows.append([t,lu,"__STATE__","","state",d.get("percent_reporting"),cnd.get("name"),cnd.get("party"),cnd.get("votes")])
with open(f"probe2/civicapi/series_{rid}.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["snapshot_utc","source_last_updated","region","fips","region_type","pct_reporting","candidate","party","votes"]); w.writerows(rows)
print(rid,"snapshots",len(ts),"fetched codes",codes,"secs",round(time.time()-t0,1),"rows",len(rows),
      "rate hdrs",{k:v for k,v in (hdr or {}).items() if 'limit' in k.lower() or 'rate' in k.lower()})
