"""Locked: AI tools and photos not used for tuning. python t_images2.py <hq|chat>"""
import sys,glob,random,json,collections,numpy as np
q0=sys.argv[1]; sys.argv=['x','none','test']; sys.path[:0]=['research','.']; exec(open('research/t_media.py').read().split("if what=='images'")[0]); from fit_mcp import look; from PIL import Image
L=[]
for f in sorted(glob.glob('data/images2/*.parquet')):
    for r in pq.read_table(f).to_pylist():
        if str(r['nsfw_flag'])=='False' and min(Image.open(io.BytesIO(r['image_data'])).size)>=64: L.append((r['label'],r['model_name'] if r['label'] else 'real '+r['real_source'],r['image_data']))
R=random.Random(31); by=collections.defaultdict(list); [by[x[1]].append(x) for x in L]; L=[y for k,v in by.items() for y in R.sample(v,min(len(v),90 if not k.startswith('real') else 260 if 'LAION' in k else 60))]
S=[(l,g,look.ai_image(jpeg(b,92 if q0=='hq' else 70,None if q0=='hq' else 1280))) for l,g,b in L]; a=np.array([x[2] for x in S if x[0]]); r=np.array([x[2] for x in S if not x[0]])
O=dict(ai=len(a),real=len(r),auc=auc(a,r),ai_caught=round(float((a>=look.AI['weak']).mean()),3),ai_strong=round(float((a>=look.AI['strong']).mean()),3),real_flagged=round(float((r>=look.AI['weak']).mean()),3),real_strong=round(float((r>=look.AI['strong']).mean()),3),groups={g:[len([1 for x in S if x[1]==g]),round(float(np.mean([x[2]>=look.AI['strong'] for x in S if x[1]==g])),2)] for g in sorted({x[1] for x in S})}); print(q0,O); json.dump(O,open(f'results/images2_{q0}.json','w'),indent=1)
