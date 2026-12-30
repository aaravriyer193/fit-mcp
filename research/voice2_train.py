"""Second AI-voice model. Locked before training: ElevenLabs set B, Urdu, half of Arabic and Hindi, one Mac voice half, and 9 whole AI tools."""
import json,sys,zlib,numpy as np,torch
from sklearn.metrics import roc_curve
D='mps'; G=json.load(open('data/voices/meta.json')); GF=np.load('data/voices/f.npy',mmap_mode='r'); V=json.load(open('data/v2/meta.json')); VF=np.load('data/v2/f.npy',mmap_mode='r'); M=json.load(open('../toolmark/data/prep/meta.json')); MF=np.load('../toolmark/data/prep/f.npy',mmap_mode='r')
tools=sorted({x['tool'] for x in M if x['tool']!='REAL'}); LT={t for t in tools if zlib.crc32(t.encode())%7==0}; h2=lambda n:zlib.crc32(n.encode())%2; LS=(5,7,9)
R=[]
for i,g in enumerate(G): R.append((0,i,g['fake'],'libri' if g['set']=='libri' else g['name'][:7] if not g['fake'] else 'g_'+g['name'][:2],False))
for i,v in enumerate(V): s=v['set']; R.append((1,i,v['fake'],s,s.startswith('eleven_b') or s=='fleurs_ur_pk' or (s in('fleurs_ar_eg','fleurs_hi_in','mac_Majed','mac_Lekha') and h2(v['name'])==1)))
for i,m in enumerate(M): R.append((2,i,int(m['tool']!='REAL'),'R'+m['lang'] if m['tool']=='REAL' else m['tool'],m['tool'] in LT))
FS=(GF,VF,MF); eer=lambda y,s:(lambda f,t:float((f[k:=np.argmin(abs(f-(1-t)))]+1-t[k])/2))(*roc_curve(y,s)[:2])
def load(I,l): 
    o=np.zeros((len(I),4,2048),'float32')
    for s in range(3):
        k=[a for a,i in enumerate(I) if R[i][0]==s]
        if k: j=np.array([R[I[a]][1] for a in k]); u=np.argsort(j); o[np.array(k)[u]]=FS[s][j[u]][:,:,l]
    return torch.from_numpy(o)
class H(torch.nn.Module):
    def __init__(s,mu,sd,hid=48): super().__init__(); s.mu,s.sd=mu,sd; s.a=torch.nn.Linear(2048,hid); s.b=torch.nn.Linear(hid,1); s.c=torch.nn.Linear(2048,1)
    def forward(s,x): z=((x-s.mu)/s.sd).clamp(-8,8); d=torch.nn.functional.dropout(z,.35,s.training); return (s.b(torch.nn.functional.gelu(s.a(d)))+s.c(d))[...,0]
def fit(X,y,g,seed=0,steps=900):
    torch.manual_seed(seed); mu=X.mean((0,1)); sd=X.std((0,1))+1e-3; m=H(mu,sd).to(D); fam={}
    for k,v in zip(g,y): fam.setdefault(int(v),set()).add(k)
    c={k:0 for k in g}
    for k in g: c[k]+=1
    pr=torch.tensor([1/(c[k]**.6) for k in g]); t=torch.tensor(y,dtype=torch.float32); 
    for v in(0,1): pr[t==v]/=pr[t==v].sum()
    o=torch.optim.AdamW(m.parameters(),lr=6e-4,weight_decay=.08); sc=torch.optim.lr_scheduler.OneCycleLR(o,1.5e-3,steps); gn=torch.Generator().manual_seed(seed)
    for _ in range(steps):
        i=torch.multinomial(pr,384,True,generator=gn); q=torch.randint(0,4,(384,),generator=gn); x=X[i.to(D),q.to(D)]; yy=t[i].to(D); lam=torch.rand(384,1,device=D)*.3; j=torch.randperm(384,device=D); x=x*(1-lam)+x[j]*lam; yy=yy*(1-lam[:,0])+yy[j]*lam[:,0]
        l=torch.nn.functional.binary_cross_entropy_with_logits(m(x),yy); o.zero_grad(); l.backward(); o.step(); sc.step()
    return m.eval()
@torch.inference_mode()
def sc_(m,X): return m(X).cpu().numpy()
if __name__=='__main__':
    tr=[i for i,x in enumerate(R) if not x[4]]; te=[i for i,x in enumerate(R) if x[4]]; y=np.array([R[i][2] for i in tr]); g=np.array([R[i][3] for i in tr]); print('train',len(tr),'real',int((y==0).sum()),'locked',len(te),'locked tools',sorted(LT),flush=True)
    X={l:load(tr,l).to(D) for l in LS}; real=sorted({k for k,v in zip(g,y) if not v}); fake=sorted({k for k,v in zip(g,y) if v}); S=np.zeros((len(tr),4)); r=np.random.default_rng(4); r.shuffle(real); r.shuffle(fake)
    for k in range(5):
        ho=set(real[k::5])|set(fake[k::5]); a=np.array([q not in ho for q in g]); A=torch.from_numpy(np.where(a)[0]).to(D); B=torch.from_numpy(np.where(~a)[0]).to(D); S[~a]=np.mean([sc_(fit(X[l][A],y[a],g[a],k),X[l][B]) for l in LS],0); print('fold',k,round(eer(y[~a],S[~a][:,1])*100,1),flush=True)
    SK={'Ren','Rde'}  # MLAAD fakes were cloned from these very recordings, so they cannot stand in for unseen real voices
    grp=lambda f,v:float(np.mean([f(S[g==q]) for q in sorted(set(g[y==v])-SK)])); C=np.linspace(-6,8,1401); fa=np.array([grp(lambda s:(s>=c).mean(),0) for c in C]); K=[float(np.percentile(S[y==0],50)),float(C[np.argmax(fa<=.02)]),float(C[np.argmax(fa<=.005)])]; print('pooled error %',round(eer(y,S[:,1])*100,1),'limits',np.round(K,2),'caught weak/strong by group',round(grp(lambda s:(s>=K[1]).mean(),1),3),round(grp(lambda s:(s>=K[2]).mean(),1),3),'real flagged',round(grp(lambda s:(s>=K[1]).mean(),0),3)); np.savez('data/v2/oof.npz',S=S,y=y,g=g); print('worst real',sorted([(round(float((S[g==q]>=K[1]).mean()),3),q) for q in real])[-4:],'worst fake',sorted([(round(float((S[g==q]>=K[1]).mean()),2),q) for q in fake])[:8])
    W=[fit(X[l],y,g,9) for l in LS]; n=lambda t:t.detach().cpu().numpy(); np.savez('models/ai_voice2.npz',mu=np.stack([n(m.mu) for m in W]),sd=np.stack([n(m.sd) for m in W]),a=np.stack([n(m.a.weight) for m in W]),ab=np.stack([n(m.a.bias) for m in W]),b=np.stack([n(m.b.weight) for m in W]),bb=np.stack([n(m.b.bias) for m in W]),c=np.stack([n(m.c.weight) for m in W]),cb=np.stack([n(m.c.bias) for m in W]),real=K[0],weak=K[1],strong=K[2],layers=LS); print('saved')
    yt=np.array([R[i][2] for i in te]); gt=np.array([R[i][3] for i in te]); T={l:load(te,l).to(D) for l in LS}; z=np.mean([sc_(m,T[l]) for m,l in zip(W,LS)],0); o=np.load('models/ai_voice.npz'); zo=np.mean([((((T[l].cpu().numpy()-o['mu'][i])/o['sd'][i]).clip(-8,8))@o['w'][i]+o['b'][i]) for i,l in enumerate(LS)],0); O={}
    for n,q,w,st in(('new',z,K[1],K[2]),('old',zo,float(o['weak']),float(o['strong']))):
        O[n]={c:dict(error=round(eer(yt,q[:,j]),3),ai_caught=round(float((q[yt==1,j]>=w).mean()),3),ai_strong=round(float((q[yt==1,j]>=st).mean()),3),real_flagged=round(float((q[yt==0,j]>=w).mean()),3),real_strong=round(float((q[yt==0,j]>=st).mean()),3)) for j,c in enumerate(('clean','whatsapp','phone','forwarded'))}; O[n]['groups_whatsapp']={k:round(float((q[gt==k,1]>=w).mean()),2) for k in sorted(set(gt))}
    O['clips']=dict(ai=int(yt.sum()),real=int((yt==0).sum())); json.dump(O,open('results/voice2_test_b.json','w'),indent=1); [print(n,json.dumps(O[n])) for n in O]
