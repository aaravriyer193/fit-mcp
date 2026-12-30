"""Two website-name models, for free-hosted and normal sites. Split by registered site or label."""
import random,json,re,numpy as np,zlib,os
from fit_mcp.links import *
from fit_mcp.links import feats,DIM
from concurrent.futures import ProcessPoolExecutor
def M(L):
    from scipy.sparse import csr_matrix
    with ProcessPoolExecutor(8) as e: F=list(e.map(feats,L,chunksize=2000))
    return csr_matrix((np.repeat([1/np.sqrt(len(f)) for f in F],[len(f) for f in F]),np.concatenate(F),np.r_[0,np.cumsum([len(f) for f in F])]),shape=(len(L),DIM))
if __name__=='__main__':
    from sklearn.linear_model import SGDClassifier
    T=open('data/sites/top_all.txt').read().split(); P=[x.strip().lower() for x in open('data/sites/past.txt') if re.fullmatch(r'[\w.-]{4,120}',x.strip()) and '.' in x]; r=random.Random(21); r.shuffle(P); top=set(T); H=open('data/sites/honest_free.txt').read().split(); fold=lambda h:zlib.crc32(reg(h,True).encode())%10
    own=list({reg(p):p for p in P if not free_host(p) and reg(p) not in top}.values())[:130000]; free=[p for p in P if free_host(p)][:90000]; G=r.sample(T,200000); GL=[EX2(t).domain+'.vercel.app' for t in r.sample(T,60000)]; out={}; lock={}
    for n,pos,neg,extra in(('own',own,G,[]),('free',free,H,GL)):
        a,b=[p for p in pos if fold(p)<7],[g for g in neg if fold(g)<7]; ex=[g for g in extra if fold(g)<7]; w=np.r_[np.ones(len(a))/len(a),np.ones(len(b))/len(b)*(.5 if ex else 1),np.ones(len(ex))/max(1,len(ex))*.5]; y=np.r_[np.ones(len(a)),np.zeros(len(b)+len(ex))]; X=M(a+b+ex); best=None
        va,vb=M([p for p in pos if fold(p)in(7,8)][:15000]),M([g for g in neg if fold(g)in(7,8)])
        for al in(1e-6,4e-6,1.5e-5):
            m=SGDClassifier(loss='log_loss',alpha=al,max_iter=25,tol=None,average=True,random_state=0).fit(X,y,sample_weight=w*len(y)/w.sum()); W=m.coef_[0]; B=float(m.intercept_[0]); sp,sn=va@W+B,vb@W+B; k=[float(np.percentile(sn,q)) for q in(98,99.6)]; c=[(sp>=q).mean() for q in k]; print(n,'train',len(a),len(b),len(ex),'alpha',al,'tune honest',len(sn),'caught at 2%/0.4% false',np.round(c,3),flush=True)
            if best is None or c[0]>best[0]: best=(c[0],W,B,k)
        _,W,B,k=best; out|={n+'_w':W.astype('float16'),n+'_b':B,n+'_weak':k[0],n+'_strong':k[1]}; lock[n]=dict(phish=[p for p in pos if fold(p)==9][:8000],honest=[g for g in neg if fold(g)==9][:20000])
    np.savez_compressed('models/site_names.npz',**out); json.dump(lock,open('data/sites/locked.json','w')); print(os.path.getsize('models/site_names.npz')//1000,'KB')
