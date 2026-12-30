import json,random,sys
from fit_mcp.links import *
part=sys.argv[1]; r=random.Random(8); P=sorted({host(x) for x in open('data/sites/phish.txt').read().split()}); r.shuffle(P); T=open('data/sites/top.txt').read().split(); G=T[:2000]+r.sample(T[2000:],6000); r.shuffle(G); own=set(BRANDS.values()); G=[g for g in G if g not in own]
P=P[:len(P)//2] if part=='tune' else P[len(P)//2:]; G=G[:len(G)//2] if part=='tune' else G[len(G)//2:]; p=[(x,*lookalike(x)) for x in P]; g=[(x,*lookalike(x)) for x in G]
R=dict(phishing_sites=len(P),caught_any=round(sum(a[1]>=2 for a in p)/len(p),3),caught_strong=round(sum(a[1]>=3 for a in p)/len(p),3),popular_sites=len(G),wrongly_flagged=round(sum(a[1]>=2 for a in g)/len(g),4),wrongly_strong=round(sum(a[1]>=3 for a in g)/len(g),4)); print(part,R); json.dump(R,open(f'results/links_{part}.json','w'))
if part=='tune': print('FALSE',[(a[0],a[1],a[2]) for a in g if a[1]>=2][:45]); print('MISSED',[a[0] for a in p if a[1]<2][:60])
