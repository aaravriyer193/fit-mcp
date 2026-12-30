import json,re; from fit_mcp.links import *; from fit_mcp.core import http
L=json.load(open('data/sites/locked.json')); O={}
def go(n,p,g):
    a=[site_name(x)[0] for x in p]; b=[site_name(x)[0] for x in g]; q=[lookalike(x)[0]>=2 for x in p]; O[n]=dict(scam=len(p),caught=round(sum(x is not None for x in a)/len(a),3),caught_strong=round(a.count('strong')/len(a),3),old_rules_caught=round(sum(q)/len(q),3),honest=len(g),flagged=round(sum(x is not None for x in b)/len(b),4),flagged_strong=round(b.count('strong')/len(b),4)); print(n,O[n],flush=True)
go('normal sites',L['own']['phish'][:4000],L['own']['honest'][:4000]); go('free-hosted sites',L['free']['phish'][:4000],L['free']['honest'])
seen={x.strip().lower() for x in open('data/sites/past.txt')}|{host(x) for x in open('data/sites/phish.txt').read().split()}; F=sorted({host(x) for x in http('https://openphish.com/feed.txt').decode().split()}-seen); F=[f for f in F if reg(f,True) not in {reg(s,True) for s in seen}]; print('fresh',len(F))
if len(F)>5: go('reported today, never seen',F,L['own']['honest'][4000:6000])
json.dump(O,open('results/links2_test.json','w'),indent=1)
