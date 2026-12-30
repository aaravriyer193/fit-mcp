"""How often do weather records disagree with real airport observers? Airports split: tune / locked."""
from pathlib import Path
import csv,io,json,sys,random,time,urllib.parse as q
from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor
from fit_mcp.core import http; from fit_mcp.timeplace import check_weather,VARS
A={'tune':'EGLL CYYZ KSEA RJTT WSSS ENGM OMDB LFPG KDEN SBGR EFHK KMIA'.split(),'test':'EDDF KORD CYVR WMKK ESSA OMAA EHAM KBOS SAEZ BIKF NZAA KSFO'.split()}
def load(s):
    import subprocess
    f=Path(f'data/metar/{s}.json'); f.parent.mkdir(exist_ok=True)
    if not f.exists(): f.write_bytes(subprocess.run(['curl','-sSf','-m','40',f'https://aviationweather.gov/api/data/metar?ids={s}&format=json&hours=336'],capture_output=True,check=True).stdout); time.sleep(2)
    J=json.loads(f.read_text()); la,lo=J[0]['lat'],J[0]['lon']; h=json.loads(http('https://api.open-meteo.com/v1/forecast?'+q.urlencode(dict(latitude=la,longitude=lo,past_days=16,forecast_days=1,hourly=VARS,timezone='UTC')),40))['hourly']; I={datetime.fromisoformat(x):i for i,x in enumerate(h['time'])}; o=[]
    for r in J:
        t=datetime.fromtimestamp(r['obsTime'],timezone.utc).replace(tzinfo=None); c=(r.get('wxString') or '').upper(); sky={x.get('cover') for x in r.get('clouds') or []}|{r.get('cover')}; seen=None
        if 'SN' in c and 'BLSN' not in c and 'VC' not in c: seen='snow falling'
        elif 'RA' in c and 'VC' not in c: seen='rain'
        elif 'OVC' in sky: seen='overcast'
        elif sky&{'CLR','SKC','NSC','CAVOK'} and not c: seen='clear sky'
        if not seen: continue
        R=[]
        for d in range(-3,5):
            u=t.replace(minute=0,second=0)+timedelta(hours=d); g=(u-t).total_seconds()/3600
            if abs(g)<=3 and u in I and h['temperature_2m'][I[u]] is not None: i=I[u]; R.append(dict(hours_from_claim=g,temperature=h['temperature_2m'][i],rain_mm=h['precipitation'][i],snow_cm=h['snowfall'][i],cloud=h['cloud_cover'][i],wind=0))
        if len(R)>4: o.append((s,seen,R))
    return o
def rep(D,name):
    out={}; r=random.Random(1)
    for k in('rain','snow falling','clear sky','overcast'):
        T=[x for x in D if x[1]==k]; opp={'rain':'clear sky','snow falling':'clear sky','clear sky':'rain','overcast':'clear sky'}[k]; F=[x for x in D if x[1]==opp]
        if not T: continue
        tr=[check_weather(x[2],k) for x in T]; fa=[check_weather(x[2],k) for x in F]; out[k]=dict(true_reports=len(T),wrongly_contradicted=round(sum(a[0] for a in tr)/len(tr),4),true_supported=round(sum(a[1] for a in tr)/len(tr),3),false_reports=len(F),false_caught=round(sum(a[0] for a in fa)/max(1,len(fa)),3),false_supported=round(sum(a[1] for a in fa)/max(1,len(fa)),3)); print(name,k,out[k])
    return out
if __name__=='__main__':
    w=sys.argv[1]
    with ThreadPoolExecutor(1) as e: D=[x for o in e.map(load,A[w]) for x in o]
    import pickle; pickle.dump(D,open(f'data/weather_{w}.pkl','wb')); R=rep(D,w); json.dump(R,open(f'results/weather_{w}.json','w'),indent=1)
