import csv,numpy as np
from functools import lru_cache
from pathlib import Path
from .core import run,FitError,INPUT
from .memory import model,onnx
SR=16000
def audio(p,secs=600,sr=SR):
    x=np.frombuffer(run(['ffmpeg','-v','error',*INPUT,'-i','file:'+str(p),'-t',str(secs),'-vn','-ac','1','-ar',str(sr),'-f','f32le','-']),'float32').copy()
    if len(x)<sr: raise FitError('That needs at least one second of sound.')
    return x
@lru_cache
def classes(): return [r['display_name'] for r in csv.DictReader(open(Path(__file__).parent/'yamnet_classes.csv'))]
def yam(x):
    with model('yamnet',lambda:onnx('yamnet.onnx')) as m: return np.concatenate([m.run(['output_0'],{'waveform':x[i:i+SR*60]})[0] for i in range(0,max(1,len(x)-SR//2),SR*60)])
def sounds(x,floor=.15):
    P=yam(x); top=P.max(0); C=classes(); out=[]
    for i in np.argsort(-top)[:12]:
        if top[i]<floor: break
        on=np.where(P[:,i]>=max(floor,top[i]*.6))[0]; out.append(dict(sound=C[i],score=round(float(top[i]),2),first_second=round(float(on[0]*.48),1),share_of_clip=round(len(on)/len(P),2)))
    return out
def transcript(p,language=None):
    if language and not (language.isalpha() and 2<=len(language)<=3): raise FitError('Use a language code such as ar or en.')
    from faster_whisper import WhisperModel
    def make():
        try: return WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
        except Exception: raise FitError('The Whisper small model is not on this computer. See the README.')
    x=audio(p)
    with model('whisper',make) as m:
        s,i=m.transcribe(x,language=language,beam_size=2,vad_filter=True); seg=[dict(start=round(a.start,1),end=round(a.end,1),text=a.text.strip(),sure=round(float(np.exp(a.avg_logprob)),2)) for a in s]
    return dict(language=i.language,language_sure=round(i.language_probability,2),segments=seg)
def tones(x4):
    """x4 is audio at 4000 Hz. Finds steady lines and slow downward slides below 480 Hz."""
    from scipy.signal import stft,medfilt
    f,t,Z=stft(x4,4000,nperseg=8192,noverlap=8192-1000,nfft=16384,boundary=None) if len(x4)>=8192 else (None,)*3
    if f is None: raise FitError('That needs at least three seconds of sound.')
    D=20*np.log10(np.abs(Z)+1e-9); lo=np.percentile(D,25,axis=1); bg=medfilt(lo,81); w=int(3/(f[1])); out=[]
    for i in range(int(20/f[1]),int(480/f[1])):
        if lo[i]-bg[i]>6 and lo[i]==lo[max(0,i-w):i+w+1].max(): out.append((round(float(f[i]),1),round(float(lo[i]-bg[i]),1)))
    return sorted(out,key=lambda a:-a[1])[:8]
SIDE=2.4
def cut_scores(x):
    """Background change score over time: compares the quiet floor of each band on both sides of every moment."""
    from scipy.signal import stft
    f,t,Z=stft(x,SR,nperseg=512,noverlap=192,boundary=None); P=np.abs(Z)**2; e=np.r_[np.linspace(60,1000,8)[:-1],np.geomspace(1000,7800,10)]; B=np.stack([10*np.log10(P[(f>=a)&(f<b)].mean(0)+1e-12) for a,b in zip(e[:-1],e[1:])]); hop=320/SR; W=int(SIDE/hop); T=B.shape[1]; S=np.zeros(T); B=np.maximum(B,np.percentile(B,95,axis=1).max()-55)
    for i in range(W,T-W,5):
        l,r=B[:,i-W:i],B[:,i:i+W]; S[i:i+5]=np.sqrt((np.r_[np.percentile(r,35,axis=1)-np.percentile(l,35,axis=1),np.percentile(r,70,axis=1)-np.percentile(l,70,axis=1)]**2).mean())
    return S,hop
CUT=dict(weak=8.7,strong=12.)
def cuts(x):
    if len(x)<SR*7: raise FitError('That needs at least seven seconds of sound.')
    S,hop=cut_scores(x); out=[]; s=S.copy()
    for _ in range(6):
        i=int(s.argmax())
        if s[i]<CUT['weak']: break
        out.append(dict(second=round(i*hop,1),score=round(float(s[i]),1))); s[max(0,i-int(SIDE/hop)):i+int(SIDE/hop)]=0
    z=x==0; run_=0; best=0
    for v in z:
        run_=run_+1 if v else 0; best=max(best,run_)
    return out,round(best/SR,2)
def voice_windows(x,secs=5,most=6):
    n=int(len(x)/320); e=np.sqrt((x[:n*320].reshape(n,320)**2).mean(1)); k=np.where(e>max(e.max()*.03,1e-5))[0]
    if len(k)<50: raise FitError('That needs at least one second of clear speech.')
    x=x[k[0]*320:(k[-1]+1)*320]; N=SR*secs
    if len(x)<N: x=np.tile(x,N//len(x)+1)[:N]
    s=np.linspace(0,len(x)-N,min(most,1+len(x)//N)).astype(int); out=[]
    for i in s:
        v=x[i:i+N]; v=np.clip(v*(.05/(np.sqrt((v**2).mean())+1e-8)),-1,1); out.append((v-v.mean())/(v.std()+1e-7))
    return np.stack(out).astype('float32')
def voice_features(x):
    with model('voice',lambda:onnx('voice_features_int8.onnx')) as m: return np.concatenate([m.run(None,{'wave':w[None]})[0] for w in voice_windows(x)])
def ai_voice(x):
    from .core import MODELS
    if not (MODELS/'ai_voice.npz').exists(): raise FitError('The AI-voice model is missing. See the README.')
    h=np.load(MODELS/'ai_voice.npz'); f=voice_features(x); Z=[]
    for i in range(f.shape[1]):
        z=np.clip((f[:,i]-h['mu'][i])/h['sd'][i],-8,8); q=z@h['a'][i].T+h['ab'][i]; from scipy.special import erf; Z.append(((q*.5*(1+erf(q/2**.5)))@h['b'][i].T+h['bb'][i]+z@h['c'][i].T+h['cb'][i])[:,0])
    return float(np.mean(Z)),float(h['weak']),float(h['strong']),float(h['real'])
