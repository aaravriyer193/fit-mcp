"""python t_media.py <tool> <tune|test>"""
import sys,io,json,glob,random,time,collections,numpy as np
from pathlib import Path
import pyarrow.parquet as pq
what,part=sys.argv[1:3]; half=lambda L,seed=4:(lambda q:q[:len(q)//2] if part=='tune' else q[len(q)//2:])(random.Random(seed).sample(L,len(L)))
def out(R): print(what,part,json.dumps(R)); json.dump(R,open(f'results/{what}_{part}.json','w'),indent=1)
def auc(a,b): from sklearn.metrics import roc_auc_score as f; return round(float(f([1]*len(a)+[0]*len(b),list(a)+list(b))),3)
def pics():
    from PIL import Image
    for f in sorted(glob.glob('data/images/*.parquet')):
        for r in pq.read_table(f).to_pylist():
            if str(r['nsfw_flag'])!='False': continue
            if min(Image.open(io.BytesIO(r['image_data'])).size)<64: continue
            yield r['label'],r['model_name'] if r['label'] else 'real '+r['real_source'],r['image_data']
def jpeg(b,q,size=None):
    from PIL import Image
    i=Image.open(io.BytesIO(b)).convert('RGB')
    if size: i.thumbnail((size,size))
    o=io.BytesIO(); i.save(o,'JPEG',quality=q); return Image.open(o).convert('RGB')
if what=='images':
    from fit_mcp import look; L=half(list(pics())); R={}
    for n,q,s in(('high quality',92,None),('sent by chat app',70,1280)):
        S=[(l,g,look.ai_image(jpeg(b,q,s))) for l,g,b in L]; a=[x[2] for x in S if x[0]]; r=[x[2] for x in S if not x[0]]; R[n]=dict(ai=len(a),real=len(r),auc=auc(a,r),real_score_percentiles={p:round(float(np.percentile(r,p)),2) for p in(50,90,95,99)},ai_caught_weak=round(float(np.mean(np.array(a)>=look.AI['weak'])),3),ai_caught_strong=round(float(np.mean(np.array(a)>=look.AI['strong'])),3),real_flagged_weak=round(float(np.mean(np.array(r)>=look.AI['weak'])),3),real_flagged_strong=round(float(np.mean(np.array(r)>=look.AI['strong'])),3),caught_by_tool={g:round(float(np.mean([x[2]>=look.AI['strong'] for x in S if x[1]==g])),2) for g in sorted({x[1] for x in S if x[0]})})
    out(R)
if what=='sounds':
    from fit_mcp.listen import audio,sounds
    M={'airplane':['Aircraft','Airplane','Jet','Propeller','Fixed-wing'],'helicopter':['Helicopter','Aircraft'],'siren':['Siren','siren','Emergency'],'car_horn':['Vehicle horn','Honk','Air horn'],'engine':['Engine','Vehicle','Idling','engine'],'train':['Train','Rail','Railroad'],'church_bells':['Bell','bell','Chime'],'rain':['Rain','rain','Water'],'thunderstorm':['Thunder'],'wind':['Wind'],'sea_waves':['Waves','Ocean','Water'],'dog':['Dog','Bark','Bow-wow'],'crickets':['Cricket','Insect'],'chirping_birds':['Bird','bird','Chirp'],'footsteps':['footsteps','Footsteps'],'clapping':['Clapping','Applause','Hands'],'laughing':['aught','Giggle','Chuckle','Snicker'],'crying_baby':['Baby cry','Crying','Whimper'],'keyboard_typing':['Typing','keyboard'],'vacuum_cleaner':['Vacuum']}
    L=half(json.load(open('data/sounds/meta.json'))); H=collections.defaultdict(list)
    for r in L: s=sounds(audio('data/sounds/'+r['filename'])); H[r['category']].append(any(any(w in x['sound'] for w in M[r['category']]) for x in s[:5]))
    out(dict(clips=len(L),right_in_top5=round(float(np.mean(sum(H.values(),[]))),3),by_sound={k:f'{sum(v)}/{len(v)}' for k,v in sorted(H.items())}))
def speech():
    import soundfile as sf
    for r in pq.read_table('data/speech/libri.parquet').to_pylist(): yield r['speaker_id'],sf.read(io.BytesIO(r['audio']['bytes']),dtype='float32')[0],r['text']
def street():
    import soundfile as sf
    for r in pq.read_table('data/voices/0.parquet').to_pylist():
        if r['label']==0: x,sr=sf.read(io.BytesIO(r['audio']['bytes']),dtype='float32',always_2d=True); yield (r['audio']['path'] or '')[:7],x.mean(1),sr
if what=='cuts':
    from scipy.signal import resample_poly; from fit_mcp.listen import cuts,CUT; from math import gcd
    by=collections.defaultdict(list)
    for s,x,sr in street():
        if len(x)>5*sr and len(by[s])<40: g=gcd(sr,16000); by[s].append(resample_poly(x,16000//g,sr//g).astype('float32'))
    for s,x,_ in speech():
        if len(x)>5*16000: by['L'+str(s)].append(x)
    K=half(sorted(by)); r=random.Random(5); C=[];J=[]; ok=0
    for _ in range(120):
        s=r.choice([k for k in K if any(len(v)>=8*16000 for v in by[k])]); x=r.choice([v for v in by[s] if len(v)>=8*16000])[:10*16000]; q,z=cuts(x); C.append(max([c['score'] for c in q],default=0)); o=r.choice([k for k in K if k!=s]); a,b=r.choice(by[s])[:5*16000],r.choice(by[o])[:5*16000]; b=b*(a.std()/(b.std()+1e-9)); q,_=cuts(np.r_[a,b]); J.append(max([c['score'] for c in q],default=0)); ok+=bool(q) and abs(q[0]['second']-len(a)/16000)<.6
    C,J=np.array(C),np.array(J); out(dict(whole=len(C),joined=len(J),auc=auc(J,C),whole_percentiles={p:round(float(np.percentile(C,p)),1) for p in(50,90,95,99)},joined_caught_weak=round(float((J>=CUT['weak']).mean()),3),joined_caught_strong=round(float((J>=CUT['strong']).mean()),3),whole_flagged_weak=round(float((C>=CUT['weak']).mean()),3),whole_flagged_strong=round(float((C>=CUT['strong']).mean()),3),right_second=round(ok/len(J),3)))
if what=='speech':
    import re,tempfile,soundfile as sf; from fit_mcp.listen import transcript
    L=half(list(speech()))[:20]; e=n=0
    def words(s): return re.sub(r"[^a-z' ]",' ',s.lower()).split()
    from fit_mcp.links import lev
    for _,x,t in L:
        with tempfile.NamedTemporaryFile(suffix='.wav') as f: sf.write(f.name,x,16000); h=' '.join(s['text'] for s in transcript(f.name)['segments'])
        a,b=words(t),words(h); d=list(range(len(b)+1))
        for i,u in enumerate(a,1):
            c=[i]
            for j,v in enumerate(b,1): c.append(min(d[j]+1,c[-1]+1,d[j-1]+(u!=v)))
            d=c
        e+=d[-1]; n+=len(a)
    out(dict(clips=len(L),words=n,word_error=round(e/n,3)))
if what=='signed':
    from fit_mcp.source import credentials,altered
    H=collections.Counter(); ex={}
    for p in half(sorted(glob.glob('data/signed/*'))):
        r=credentials(p); n=p.split('__')[-1]; bad=bool(r and altered(r)); k='none' if r is None else r['state']+(' +altered' if bad else '')+(' +AI' if r.get('ai_marked') else ''); H[k]+=1; ex.setdefault(k,[]).append((n,(r or {}).get('problems',[])[:2]))
    out(dict(H)); print({k:v[:9] for k,v in ex.items()})
