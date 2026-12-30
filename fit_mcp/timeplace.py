"""Sun, weather and place checks."""
import json,math,time,urllib.parse as q
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from .core import FitError,http
def when(local,tz):
    try: t=datetime.fromisoformat(local)
    except ValueError: raise FitError('Write the time like 2026-12-30T17:00.')
    if t.tzinfo: return t.astimezone(timezone.utc)
    try: return t.replace(tzinfo=ZoneInfo(tz)).astimezone(timezone.utc)
    except Exception: raise FitError('Give a time zone like Asia/Dubai.')
def sun(lat,lon,t):
    """NOAA solar position. Returns apparent elevation and compass direction in degrees."""
    jd=t.timestamp()/86400+2440587.5; c=(jd-2451545)/36525; r=math.radians; L=(280.46646+c*(36000.76983+c*.0003032))%360; M=357.52911+c*(35999.05029-.0001537*c); e=.016708634-c*(.000042037+.0000001267*c)
    C=math.sin(r(M))*(1.914602-c*(.004817+.000014*c))+math.sin(r(2*M))*(.019993-.000101*c)+math.sin(r(3*M))*.000289; om=125.04-1934.136*c; lam=L+C-.00569-.00478*math.sin(r(om))
    ob=23+(26+(21.448-c*(46.815+c*(.00059-c*.001813)))/60)/60+.00256*math.cos(r(om)); dec=math.asin(math.sin(r(ob))*math.sin(r(lam))); y=math.tan(r(ob/2))**2
    eq=4*math.degrees(y*math.sin(2*r(L))-2*e*math.sin(r(M))+4*e*y*math.sin(r(M))*math.cos(2*r(L))-.5*y*y*math.sin(4*r(L))-1.25*e*e*math.sin(2*r(M)))
    mins=t.hour*60+t.minute+t.second/60; ha=r(((mins+eq+4*lon)%1440)/4-180); p=r(lat); s=math.sin(p)*math.sin(dec)+math.cos(p)*math.cos(dec)*math.cos(ha); el=math.degrees(math.asin(max(-1,min(1,s))))
    az=(math.degrees(math.atan2(math.sin(ha),math.cos(ha)*math.sin(p)-math.tan(dec)*math.cos(p)))+180)%360
    if el>-1: el+=1.02/math.tan(r(el+10.3/(el+5.11)))/60
    return el,az
def shadow_ratio(el): return 1/math.tan(math.radians(el)) if el>0 else None
def angle(a,b): return abs((a-b+180)%360-180)
def check_sun(lat,lon,t,light=None,ratio=None,direction=None,spare=20):
    """Compare with everything the sun did within `spare` minutes of the claimed time."""
    W=[sun(lat,lon,t+timedelta(minutes=m)) for m in range(-spare,spare+1,5)]; el,az=sun(lat,lon,t); lo,hi=min(w[0] for w in W),max(w[0] for w in W); out=[]
    if light=='day': out.append(('light','hard' if hi<-10 else 'strong' if hi<-6 else None,hi<-6,lo>0,f'The picture shows daylight, but the sun was {abs(hi):.0f}° below the horizon at best.' if hi<-6 else 'Daylight fits the claimed time.' if lo>0 else 'The claimed time is close to sunrise or sunset, so daylight is no help.'))
    if light=='night': out.append(('light','hard' if lo>6 else 'strong' if lo>2 else None,lo>2,hi<-6,f'The picture shows a night sky, but the sun was at least {lo:.0f}° above the horizon.' if lo>2 else 'Darkness fits the claimed time.' if hi<-6 else 'The claimed time is close to sunrise or sunset, so darkness is no help.'))
    if (ratio is not None or direction is not None) and hi<=0: out.append(('shadow','hard' if hi<-6 else 'strong',True,False,'There is a sun shadow, but the sun was below the horizon.'))
    else:
        if ratio is not None:
            if not .02<=ratio<=60: raise FitError('shadow_length_ratio is the shadow length divided by the object height, between 0.02 and 60.')
            seen=math.degrees(math.atan(1/ratio)); lo2,hi2=math.degrees(math.atan(1/(ratio*1.25))),math.degrees(math.atan(1/(ratio*.8))); gap=max(0,lo2-hi,lo-hi2); out.append(('shadow length','hard' if gap>15 else 'strong' if gap>6 else None,gap>6,gap==0,f'The shadow length means the sun was about {seen:.0f}° high. At the claimed time it was {el:.0f}°.'))
        if direction is not None:
            gap=min(angle((w[1]+180)%360,direction) for w in W); steep=lo>75; out.append(('shadow direction',None if steep else 'hard' if gap>45 else 'strong' if gap>25 else None,gap>25 and not steep,gap<=15,f'The shadow points to {direction:.0f}° on the compass. It should point to about {(az+180)%360:.0f}°.'+(' The sun was nearly overhead, so direction is unreliable.' if steep else '')))
    day=t.replace(hour=0,minute=0,second=0,microsecond=0); fits=[]
    if ratio is not None or direction is not None:
        for m in range(-840,1440+840,10):
            u=day+timedelta(minutes=m); e,a=sun(lat,lon,u)
            if abs((u-t).total_seconds())<=43200 and e>0 and (ratio is None or abs(e-math.degrees(math.atan(1/ratio)))<4) and (direction is None or angle((a+180)%360,direction)<12): fits.append(u)
    return dict(elevation=round(el,1),sun_direction=round(az,1),shadow_direction=round((az+180)%360,1),shadow_length_ratio=round(shadow_ratio(el),2) if el>.5 else None),out,fits
def place(name):
    j=json.loads(http('https://nominatim.openstreetmap.org/search?'+q.urlencode(dict(q=name[:200],format='jsonv2',limit=5,addressdetails=1,extratags=0))))
    return [dict(name=x['display_name'],lat=float(x['lat']),lon=float(x['lon']),kind=x.get('type'),country=(x.get('address') or {}).get('country_code'),importance=round(float(x.get('importance') or 0),2)) for x in j]
def distance(a,b,c,d):
    a,b,c,d=map(math.radians,(a,b,c,d)); return 12742*math.asin(math.sqrt(math.sin((c-a)/2)**2+math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2))
VARS='temperature_2m,precipitation,snowfall,cloud_cover,wind_speed_10m'
def weather(lat,lon,t,around=3):
    age=(datetime.now(timezone.utc)-t).total_seconds()/86400
    if age<-.05: raise FitError('That time is in the future.')
    a=(t-timedelta(hours=around)).date().isoformat(); b=(t+timedelta(hours=around)).date().isoformat(); recent=age<6; base='https://api.open-meteo.com/v1/forecast?' if recent else 'https://archive-api.open-meteo.com/v1/archive?'
    j=json.loads(http(base+q.urlencode(dict(latitude=lat,longitude=lon,start_date=a,end_date=b,hourly=VARS,timezone='UTC')))); h=j['hourly']; R=[]
    for i,s in enumerate(h['time']):
        u=datetime.fromisoformat(s).replace(tzinfo=timezone.utc); d=(u-t).total_seconds()/3600
        if abs(d)<=around and h['temperature_2m'][i] is not None: R.append(dict(hours_from_claim=round(d,1),temperature=h['temperature_2m'][i],rain_mm=h['precipitation'][i],snow_cm=h['snowfall'][i],cloud=h['cloud_cover'][i],wind=h['wind_speed_10m'][i]))
    if not R: raise FitError('No weather record for that place and time.')
    return R,'recent model data' if recent else 'reanalysis archive'
def check_weather(R,seen):
    """Limits set on real airport reports; see results/weather.json"""
    rain=sum(r['rain_mm'] or 0 for r in R); snow=sum(r['snow_cm'] or 0 for r in R); near=[r for r in R if abs(r['hours_from_claim'])<=1.01] or R; cloud=[r['cloud'] for r in near]; allc=[r['cloud'] for r in R]; T=[r['temperature'] for r in R]
    if seen=='rain': return (rain<=0 and max(allc)<60,rain>.3,f'{rain:.1f} mm of rain was recorded within 3 hours, with cloud up to {max(allc)}%.')
    if seen=='snow falling': return (min(T)>6,(snow>0 or rain>0) and min(T)<3,f'{snow:.1f} cm of snow was recorded within 3 hours, with a low of {min(T):.0f} °C.')
    if seen=='clear sky': return (min(allc)>=95 and rain>1,max(cloud)<30,f'Cloud cover was {min(cloud)} to {max(cloud)}% near that time, with {rain:.1f} mm of rain.')
    if seen=='overcast': return (max(allc)<=20,min(cloud)>85,f'Cloud cover was {min(cloud)} to {max(cloud)}% near that time.')
    raise FitError("seen must be rain, snow falling, clear sky or overcast.")
