import sys; sys.path.insert(0,'research')
from fetch2 import *
S=['Commissar Vanishes','Voroshilov Molotov Stalin Yezhov','Lenin speech Sverdlov Square Trotsky 1920','Lenin Trotsky censored','19220900 lenin stalin gorky','General Grant at City Point composite','Pope Francis puffy jacket','Hollywood sign deepfake','Lenin League of Struggle Malchenko removed','Soviet censorship Stalin photograph','Mackenzie King photograph altered','Hitler Goebbels removed photograph','Mao photograph altered removed','Raising flag Reichstag original edited','John Kerry Jane Fonda','Trump arrest Midjourney']
seen={}
for s in S:
    for x in api(list='search',srsearch=s,srnamespace=6,srlimit=7).get('query',{}).get('search',[]): seen.setdefault(x['title'],s)
R=info(list(seen)); [r.update(search=seen.get(r['title'])) for r in R]; json.dump(R,open('data/pairs_found.json','w'),indent=1,ensure_ascii=False)
for i,r in enumerate(R): print(i,'|',r['search'][:22],'|',r['title'][5:90],r['w'],r['h'],'|',r['desc'][:80].replace('\n',' '),flush=True)
