"""Recordings: real speech, re-encoded at low quality, with and without a piece cut out."""
import io,json,random,subprocess,tempfile,numpy as np,soundfile as sf,pyarrow.parquet as pq
from fit_mcp import look; from fit_mcp.listen import audio
R=pq.read_table('data/speech/libri.parquet').to_pylist(); r=random.Random(4); X=[sf.read(io.BytesIO(x['audio']['bytes']),dtype='float32')[0] for x in R]; X=[x for x in X if len(x)>9*16000]; O=dict(pairs=0,copy_recognised=0,untouched_wrongly_marked=0,cut_found=0,different_told_apart=0); T=tempfile.mkdtemp()
def wa(x,n): sf.write(f'{T}/i.wav',x,16000); subprocess.run(['ffmpeg','-y','-v','error','-i',f'{T}/i.wav','-c:a','libopus','-b:a','16k',f'{T}/{n}.ogg'],check=True); return look.sound_print(audio(f'{T}/{n}.ogg'))
st=.125
for k,x in enumerate(X[:30]):
    a=look.sound_print(x); f=lambda g:[(s*st,e*st) for s,e in g if (e-s)*st>=1]; h,g1,g2=look.align(a,wa(x,'a'),.6); O['pairs']+=1; O['copy_recognised']+=len(h)/len(a)>=.4; O['untouched_wrongly_marked']+=bool(f(g1) or f(g2)); s=r.uniform(2.5,len(x)/16000-4.5); y=np.r_[x[:int(s*16000)],x[int((s+2)*16000):]]; h,g1,g2=look.align(a,wa(y,'b'),.6); O['cut_found']+=any(abs(u-s)<.8 and abs(v-s-2)<.8 for u,v in f(g1)); h,_,_=look.align(a,wa(X[(k+3)%len(X)],'c'),.6); O['different_told_apart']+=len(h)/min(len(a),len(X[(k+3)%len(X)])/2000)<.4
print('recordings',O); json.dump(O,open('results/copies_sound.json','w'))
