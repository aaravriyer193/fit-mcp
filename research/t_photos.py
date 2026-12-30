"""88 real Wikimedia Commons photos with camera times. Labels were made by eye before seeing the times."""
import json,re,random
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from fit_mcp.timeplace import *
M=json.load(open('data/photos/meta.json')); NIGHT={9,26,75,79}; SKIP={3,6,7,21,22,24,28,29,70,72,73,74,76,82,86}; CLEAR={10,11,15,44,46,47,49,55,69,71}; GREY={13,56,57,60,62,63,81,84}
TZ=[((25.2,55.3),'Asia/Dubai'),((48.9,2.3),'Europe/Paris'),((51.5,-.1),'Europe/London'),((40.8,-74),'America/New_York'),((35.7,139.7),'Asia/Tokyo'),((-33.9,151.2),'Australia/Sydney'),((19.1,72.9),'Asia/Kolkata'),((-23,-43.2),'America/Sao_Paulo'),((1.3,103.9),'Asia/Singapore'),((30,31.2),'Africa/Cairo'),((-33.9,18.4),'Africa/Johannesburg'),((37.8,-122.4),'America/Los_Angeles'),((41,29),'Europe/Istanbul'),((52.5,13.4),'Europe/Berlin'),((43.6,-79.4),'America/Toronto'),((55.8,37.6),'Europe/Moscow'),((-34.6,-58.4),'America/Argentina/Buenos_Aires'),((13.7,100.5),'Asia/Bangkok'),((59.9,10.8),'Europe/Oslo'),((24.5,54.4),'Asia/Dubai')]
def t_of(r): 
    z=min(TZ,key=lambda c:distance(*c[0],r['lat'],r['lon']))[1]; return datetime.strptime(r['taken'][:19],'%Y:%m:%d %H:%M:%S').replace(tzinfo=ZoneInfo(z)).astimezone(timezone.utc)
S=dict(true_claims=0,true_wrongly_contradicted=0,true_supported=0,false_claims_12h=0,false_caught=0,false_supported=0); bad=[]
for i,r in enumerate(M):
    if i in SKIP: continue
    L='night' if i in NIGHT else 'day'
    try: t=t_of(r)
    except ValueError: continue
    _,o,_=check_sun(r['lat'],r['lon'],t,L); S['true_claims']+=1; S['true_wrongly_contradicted']+=o[0][2]; S['true_supported']+=o[0][3]
    if o[0][2]: bad.append((i,r['title'][:50],r['taken'],o[0][4]))
    _,o,_=check_sun(r['lat'],r['lon'],t+timedelta(hours=12),L); S['false_claims_12h']+=1; S['false_caught']+=o[0][2]; S['false_supported']+=o[0][3]
print('photos',S); print(bad); W=dict(clear=[0,0,0],grey=[0,0,0]); 
for i,r in enumerate(M):
    k='clear' if i in CLEAR else 'grey' if i in GREY else None
    if not k: continue
    try: b,g,x=check_weather(weather(r['lat'],r['lon'],t_of(r))[0],'clear sky' if k=='clear' else 'overcast'); W[k][0]+=1; W[k][1]+=b; W[k][2]+=g
    except Exception as e: print(i,e)
print('weather [photos, contradicted, supported]',W); json.dump(dict(sun=S,weather=W),open('results/photos.json','w'),indent=1)
