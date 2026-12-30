"""The shipped voice check, end to end, on a sample of the locked clips."""
import pickle,random,zlib,json,tempfile,numpy as np
from fit_mcp.listen import ai_voice,audio
h2=lambda n:zlib.crc32(n.encode())%2; R=pickle.load(open('data/v2/clips.pkl','rb')); L=[x for x in R if x[2].startswith('eleven_b') or x[2]=='fleurs_ur_pk' or (x[2]!='eleven_a' and h2(x[0])==1)]; r=random.Random(6); A=r.sample([x for x in L if x[1]],50)+r.sample([x for x in L if not x[1]],50); s=[]
for n,f,g,b in A:
    with tempfile.NamedTemporaryFile(suffix='.'+n.split('.')[-1]) as t: t.write(b); t.flush(); s.append(ai_voice(audio(t.name,120)))
w,st=s[0][1:3]; v=np.array([x[0] for x in s]); y=np.array([x[1] for x in A]); O=dict(ai=50,real=50,ai_caught=float((v[y==1]>=w).mean()),ai_strong=float((v[y==1]>=st).mean()),real_flagged=float((v[y==0]>=w).mean()),real_highest=round(float(v[y==0].max()),2),limits=[round(w,2),round(st,2)]); print(O); json.dump(O,open('results/voice_shipped.json','w'))
