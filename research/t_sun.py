"""Sun maths against NASA JPL Horizons."""
import random,re,json,urllib.parse as q
from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor
import subprocess; from fit_mcp.timeplace import sun,angle
r=random.Random(3); P=[(25.2,55.27),(51.5,-.12),(-33.9,151.2),(64.1,-21.9),(1.3,103.8),(40.7,-74),(-54.8,-68.3),(19.1,72.9)]
def one(p):
    t=datetime(2015+r.randrange(12),1+r.randrange(12),1+r.randrange(28),tzinfo=timezone.utc); u=dict(format='text',COMMAND="'10'",EPHEM_TYPE='OBSERVER',CENTER="'coord@399'",SITE_COORD=f"'{p[1]},{p[0]},0'",START_TIME=f"'{t:%Y-%m-%d}'",STOP_TIME=f"'{t+timedelta(days=1):%Y-%m-%d}'",STEP_SIZE="'1h'",QUANTITIES="'4'",APPARENT='REFRACTED',CSV_FORMAT='YES'); s=subprocess.run(['curl','-sS','-m','40','https://ssd.jpl.nasa.gov/api/horizons.api?'+q.urlencode(u)],capture_output=True,check=True).stdout.decode(); o=[]
    for l in s.split('$$SOE')[1].split('$$EOE')[0].strip().splitlines():
        c=[x.strip() for x in l.split(',')]; n=[float(x) for x in c[1:] if re.fullmatch(r'-?\d+\.\d+',x)]
        if len(n)<2: continue
        d=datetime.strptime(c[0],'%Y-%b-%d %H:%M').replace(tzinfo=timezone.utc); e,a=sun(*p,d)
        if n[1]>2: o.append((abs(e-n[1]),angle(a,n[0])))
    return o
with ThreadPoolExecutor(4) as e: O=[x for p in e.map(one,P) for x in p]
R=dict(points=len(O),height_error_max_deg=round(max(a for a,_ in O),3),direction_error_max_deg=round(max(b for _,b in O),3)); print('sun',R); json.dump(R,open('results/sun.json','w'))
