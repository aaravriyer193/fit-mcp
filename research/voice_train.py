"""Trains the AI-voice check on saved features (toolmark environment). Picks layers with held-out groups, then exports a small model."""
import json,sys,numpy as np,torch
sys.path.insert(0,'../toolmark/src')
G=json.load(open('data/voices/meta.json')); GF=np.load('data/voices/f.npy',mmap_mode='r'); M=json.load(open('../toolmark/data/prep/meta.json')); MF=np.load('../toolmark/data/prep/f.npy',mmap_mode='r')
grp=lambda g:g['name'][:7] if not g['fake'] else g['name'][:2]
for g in G: g['g']='libri' if g['set']=='libri' else grp(g)
TEST={'yt_0008','yt_0011','yt_0012','yt_0004','yt_0005','libri','el','hu'}
i=lambda f:np.array([k for k,g in enumerate(G) if f(g)]); tr,te=i(lambda g:g['g'] not in TEST),i(lambda g:g['g'] in TEST); r=np.random.default_rng(0); m=np.array(sorted(r.permutation(len(M))[:4200].tolist()+[k for k,x in enumerate(M) if x['tool']=='REAL'])); m=np.unique(m)
y=np.r_[[float(G[k]['fake']) for k in tr],[float(M[k]['tool']!='REAL') for k in m]]; gr=np.array([G[k]['g'] for k in tr]+[('R'+M[k]['lang'] if M[k]['tool']=='REAL' else M[k]['tool']) for k in m]); print('train',len(y),'groups',len(set(gr)),'gary groups',sorted({G[k]['g'] for k in tr}),'locked',len(te),flush=True)
D='mps'; eer=lambda y,s:(lambda f,t:float((f[np.argmin(abs(f-(1-t)))]+1-t[np.argmin(abs(f-(1-t)))])/2))(*__import__('sklearn.metrics',fromlist=['x']).roc_curve(y,s)[:2])
def data(l): return torch.from_numpy(np.concatenate([GF[tr][:,:,l],MF[m][:,:,l]]).astype('float32')).to(D)
def fit(X,y,g,steps=500,wd=.02):
    mu=X.mean((0,1)); sd=X.std((0,1))+1e-3; Z=((X-mu)/sd).clamp(-8,8); w=torch.zeros(Z.shape[-1],device=D,requires_grad=True); b=torch.zeros(1,device=D,requires_grad=True); c={k:(g==k).sum() for k in set(g)}; nf=len({k for k,v in zip(g,y) if v}); nr=len({k for k,v in zip(g,y) if not v}); W=torch.tensor([1/c[k]/(nf if v else nr) for k,v in zip(g,y)],device=D,dtype=torch.float32); Y=torch.tensor(y,device=D,dtype=torch.float32); o=torch.optim.AdamW([w,b],lr=3e-3,weight_decay=wd)
    for _ in range(steps):
        q=torch.randint(0,4,(len(Z),),device=D); s=Z[torch.arange(len(Z),device=D),q]@w+b; l=(W*torch.nn.functional.binary_cross_entropy_with_logits(s,Y,reduction='none')).sum()+2e-3*w.abs().sum()/10; o.zero_grad(); l.backward(); o.step()
    return mu,sd,w.detach(),b.detach()
def sc(h,X): mu,sd,w,b=h; return ((((X-mu)/sd).clamp(-8,8))@w+b).cpu().numpy()
LS=(5,7,9)
if __name__=='__main__':
    real=sorted({k for k,v in zip(gr,y) if not v}); fake=sorted({k for k,v in zip(gr,y) if v}); X={l:data(l) for l in LS}; S=[];Y=[];C=[]
    for k in range(4):
        ho=set(real[k::4]+fake[k::4]); a=np.array([g not in ho for g in gr]); A,B=[torch.from_numpy(v).to(D) for v in(a,~a)]; S.append(np.mean([sc(fit(X[l][A],y[a],gr[a]),X[l][B]) for l in LS],0)); Y.append(y[~a]); C.append(eer(y[~a],S[-1][:,1]))
    s,q=np.concatenate(S),np.concatenate(Y); print('layers',LS,'held-out error %',round(np.mean(C)*100,1),np.round(np.array(C)*100,1),'by condition',[round(eer(q,s[:,c])*100,1) for c in range(4)]); R=s[q==0].ravel(); F=s[q==1].ravel(); k=[float(np.percentile(R,p)) for p in(50,93,99)]; print('thresholds',np.round(k,2),'caught weak/strong',(F>=k[1]).mean().round(3),(F>=k[2]).mean().round(3))
    H=[fit(X[l],y,gr) for l in LS]; np.savez('models/ai_voice.npz',**{n:np.stack([h[i].cpu().numpy() for h in H]) for i,n in enumerate(('mu','sd','w','b'))},real=k[0],weak=k[1],strong=k[2],layers=LS)
    T=[torch.from_numpy(GF[te][:,:,l].astype('float32')).to(D) for l in LS]; z=np.mean([sc(h,t) for h,t in zip(H,T)],0); yt=np.array([G[i]['fake'] for i in te]); g=np.array([G[i]['g'] for i in te]); O={}
    for c,n in((0,'clean'),(1,'whatsapp'),(2,'phone')): O[n]=dict(error=round(eer(yt,z[:,c]),3),ai=int(yt.sum()),real=int((yt==0).sum()),ai_caught_weak=round(float((z[yt==1,c]>=k[1]).mean()),3),ai_caught_strong=round(float((z[yt==1,c]>=k[2]).mean()),3),real_flagged_weak=round(float((z[yt==0,c]>=k[1]).mean()),3),real_flagged_strong=round(float((z[yt==0,c]>=k[2]).mean()),3))
    O['by_group_whatsapp']={k2:dict(n=int((g==k2).sum()),flagged_weak=round(float((z[g==k2,1]>=k[1]).mean()),2),flagged_strong=round(float((z[g==k2,1]>=k[2]).mean()),2)) for k2 in sorted(set(g))}; json.dump(O,open('results/voice_test.json','w'),indent=1); print(json.dumps(O))
