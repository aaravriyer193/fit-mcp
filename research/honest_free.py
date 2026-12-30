"""Honest free-hosted names: homepages listed on public GitHub projects. Names only; no site is opened."""
import json,time,urllib.parse as q,urllib.request as u
from fit_mcp.links import host,free_host
S=set(); Q=['topic:portfolio','topic:website','topic:nextjs','topic:vercel','topic:netlify','topic:cloudflare-pages','topic:github-pages','topic:blog','topic:react','topic:game','topic:hackathon','topic:education','topic:documentation','topic:ecommerce','topic:calculator','topic:weather','topic:firebase','topic:astro','topic:svelte','topic:music']
for y in Q:
    for p in(1,2,3):
        for s in('stars','updated'):
            try: j=json.load(u.urlopen(u.Request('https://api.github.com/search/repositories?'+q.urlencode(dict(q=y+' stars:>=2',sort=s,per_page=100,page=p)),headers={'User-Agent':'fit-research'}),timeout=30))
            except Exception as e: time.sleep(20); continue
            for r in j['items']:
                h=r.get('homepage') or ''
                try: h=host(h)
                except Exception: continue
                if free_host(h): S.add(h)
            time.sleep(6.3)
    open('data/sites/honest_free.txt','w').write('\n'.join(sorted(S))); print(y,len(S),flush=True)
