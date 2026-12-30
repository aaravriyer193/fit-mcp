"""Run with toolmark's environment from the toolmark folder. Same clean-up for every clip, real or fake."""
import sys,io,json,time,numpy as np; sys.path.insert(0,'src')
from audio import *
from concurrent.futures import ProcessPoolExecutor
import soundfile as sf
def one(a):
    i,b=a; x=np.frombuffer(ff(['-i','-','-ac','1','-ar',str(SR),'-f','f32le','-'],b),'float32').copy(); sr=SR
    if sr!=SR: g=gcd(sr,SR); x=resample_poly(x,SR//g,sr//g).astype('float32')
    x=tidy(x)
    if x is None: return None
    o=[]
    for j,c in enumerate(CONDS[:4]):
        r=np.random.default_rng(i*10+j); y=condition(crop(level(x),None if c=='clean' else r),c,r); o.append(np.pad(y,(0,max(0,N-len(y))))[:N])
    return np.stack(o)
if __name__=='__main__':
    import subprocess,torch
    from extract import backbone,feats
    import pickle; R=pickle.load(open('../fit/data/v2/clips.pkl','rb'))
    with ProcessPoolExecutor(10) as e: W=list(e.map(one,[(i,r[3]) for i,r in enumerate(R)],chunksize=16))
    k=[i for i,w in enumerate(W) if w is not None]; m=backbone(); t=time.time(); F=np.zeros((len(k),4,25,2048),'float16')
    for c in range(4):
        for s in range(0,len(k),48): F[s:s+48,c]=feats(m,torch.from_numpy(np.stack([W[i][c] for i in k[s:s+48]])).to('mps')).cpu().numpy()
    np.save('../fit/data/v2/f.npy',F); json.dump([dict(name=R[i][0],fake=R[i][1],set=R[i][2]) for i in k],open('../fit/data/v2/meta.json','w')); print(len(R),'kept',len(k),round(time.time()-t),'s')
