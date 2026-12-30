"""Extra false-alarm check: 88 ordinary real photos from Wikimedia Commons."""
import json,numpy as np; from fit_mcp.look import rgb,ai_image,AI,text,compare; from PIL import Image
import random,cv2
M=json.load(open('data/photos/meta.json')); P=['data/photos/'+m['file'] for m in M]; s=np.array([ai_image(rgb(p)) for p in P]); O=dict(photos=len(P),flagged_weak=round(float((s>=AI['weak']).mean()),3),flagged_strong=round(float((s>=AI['strong']).mean()),3)); r=random.Random(7); bad=good=0; cl=0; ok=0; half=P[44:]
import io
def chat(i): b=io.BytesIO(); i.resize((int(i.width*.8),int(i.height*.8))).save(b,'JPEG',quality=60); return Image.open(b).convert('RGB')
for k,p in enumerate(half):
    a=rgb(p); c=chat(a.crop((int(a.width*.04),0,a.width,int(a.height*.97)))); q=compare(a,c); cl+=1; good+=q['same']; bad+=bool(q.get('changed_areas'))
    e=a.copy(); o=rgb(half[(k+5)%len(half)]); w,h=int(a.width*.16),int(a.height*.16); x,y=r.randrange(int(a.width*.1),int(a.width*.7)),r.randrange(int(a.height*.1),int(a.height*.7)); e.paste(o.resize((w,h)),(x,y)); q=compare(a,chat(e)); ok+=any(b[0]<(x+w/2)/a.width<b[2] and b[1]<(y+h/2)/a.height<b[3] for b in q.get('changed_areas',[]))
O['compare']=dict(pictures=cl,copy_recognised=round(good/cl,3),untouched_wrongly_marked=round(bad/cl,3),pasted_area_found=round(ok/cl,3)); print(O); json.dump(O,open('results/commons.json','w'),indent=1)
