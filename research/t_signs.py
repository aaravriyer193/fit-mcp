import json,re; from fit_mcp.look import text
W={49:'PIER',58:'KLIMASCHUTZ',72:'PARAGON',79:'SIAM',81:'Byporten',24:'TAXI',28:'Bayfront',59:'112',73:'BMW|7',77:'Drypers',46:'',37:'ar'}; M=json.load(open('data/photos/meta.json')); o={}
for i,w in W.items():
    t=[x['text'] for x in text('data/photos/'+M[i]['file'])]; j=' '.join(t); o[i]=(bool(re.search(r'[\u0600-\u06ff]{2,}',j)) if w=='ar' else not t if not w else bool(re.search(w,j,re.I))); print(i,w or '(nothing)',o[i],t[:7])
print('signs',sum(o.values()),'of',len(o)); json.dump(dict(right=sum(o.values()),photos=len(o)),open('results/signs.json','w'))
