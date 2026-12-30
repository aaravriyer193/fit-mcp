import numpy as np
from .core import FitError,run,INPUT
from .memory import model,onnx
def rgb(p,most=6000):
    from PIL import Image,ImageOps
    import pillow_heif; pillow_heif.register_heif_opener(); Image.MAX_IMAGE_PIXELS=120_000_000
    try: im=ImageOps.exif_transpose(Image.open(p)).convert('RGB')
    except Exception: raise FitError('Could not read that image.')
    if max(im.size)>most: im.thumbnail((most,most))
    return im
AI=dict(weak=-5.2,strong=-2.4)
def ai_image(im):
    """Average of seven views: the middle, both ends and a mirror at one size, and three closer crops."""
    from PIL import Image
    if min(im.size)<64: raise FitError('That image is too small to judge.')
    def size(s): k=s/min(im.size); return im.resize((max(384,round(im.width*k)),max(384,round(im.height*k))),Image.BICUBIC)
    def crop(i,x,y): x,y=int((i.width-384)*x),int((i.height-384)*y); return i.crop((x,y,x+384,y+384))
    a=size(440); b=size(700) if min(im.size)>=600 else a; wide=im.width>im.height; m=crop(a,.5,.5); V=[m,crop(a,*((0,.5) if wide else (.5,0))),crop(a,*((1,.5) if wide else (.5,1))),m.transpose(0),crop(b,.2,.2),crop(b,.8,.8),crop(b,.5,.5)]
    with model('ai_image',lambda:onnx('ai_image.onnx')) as s: return float(np.mean([s.run(None,{'pixel_values':((np.asarray(v,'float32')/255-[.48145466,.4578275,.40821073])/[.26862954,.26130258,.27577711]).transpose(2,0,1)[None].astype('float32')})[0][0,0] for v in V]))
def compare(a,b):
    """Line two pictures up, then box what differs. Boxes are in the first picture's coordinates, as shares of its size."""
    import cv2
    A,B=[cv2.cvtColor(np.asarray(i),cv2.COLOR_RGB2BGR) for i in(a,b)]; s=1000/max(A.shape[:2]); A=cv2.resize(A,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); s=1000/max(B.shape[:2]); B=cv2.resize(B,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
    ga,gb=[cv2.cvtColor(i,cv2.COLOR_BGR2GRAY) for i in(A,B)]; o=cv2.SIFT_create(3000); ka,da=o.detectAndCompute(ga,None); kb,db=o.detectAndCompute(gb,None)
    if da is None or db is None or len(ka)<8 or len(kb)<8: return dict(same=False,matches=0)
    g=[m for m,n in (q for q in cv2.BFMatcher().knnMatch(db,da,k=2) if len(q)==2) if m.distance<.7*n.distance]
    if len(g)<12: return dict(same=False,matches=len(g))
    H,k=cv2.findHomography(np.float32([kb[m.queryIdx].pt for m in g]),np.float32([ka[m.trainIdx].pt for m in g]),cv2.RANSAC,3.); n=int(k.sum()) if k is not None else 0
    if H is None or n<15 or n/len(g)<.25: return dict(same=False,matches=n)
    h,w=ga.shape; C=cv2.warpPerspective(B,H,(w,h)); M=cv2.erode(cv2.warpPerspective(np.full(gb.shape,255,'uint8'),H,(w,h)),np.ones((15,15))); la,lc=[cv2.GaussianBlur(cv2.cvtColor(i,cv2.COLOR_BGR2LAB),(0,0),2.2).astype('float32') for i in(A,C)]; ok=M>0
    if ok.mean()<.05: return dict(same=False,matches=n)
    for c in range(3): x,y=lc[...,c][ok],la[...,c][ok]; lc[...,c]=(lc[...,c]-np.median(x))*(np.percentile(y,90)-np.percentile(y,10)+4)/(np.percentile(x,90)-np.percentile(x,10)+4)+np.median(y)
    d=np.sqrt(((la-lc)**2*[1,1.5,1.5]).sum(2)); ed=cv2.GaussianBlur(cv2.morphologyEx(la[...,0],cv2.MORPH_GRADIENT,np.ones((5,5))),(0,0),2); d=np.where(ok,d/(1+ed/18),0); base=float(np.median(d[ok])); t=max(DIFF['level'],base*4); m=cv2.morphologyEx((d>t).astype('uint8'),cv2.MORPH_OPEN,np.ones((5,5))); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((25,25)))
    q,_,st,_=cv2.connectedComponentsWithStats(m); R=[(int(v[4]),[round(v[0]/w,3),round(v[1]/h,3),round((v[0]+v[2])/w,3),round((v[1]+v[3])/h,3)]) for v in st[1:q] if v[4]>DIFF['area']*w*h]; R.sort(reverse=True)
    return dict(same=True,matches=n,overlap=round(float(ok.mean()),2),changed_share=round(float(m[ok].mean()),4),changed_areas=[r[1] for r in R[:8]])
DIFF=dict(level=14.,area=.0012)
def frames(p,fps=2,secs=600,size=(32,18)):
    r=run(['ffmpeg','-v','error',*INPUT,'-i','file:'+str(p),'-t',str(secs),'-vf',f'fps={fps},scale={size[0]}:{size[1]}:flags=area,format=gray','-f','rawvideo','-'],timeout=400); return np.frombuffer(r,'uint8').reshape(-1,size[1],size[0]).astype('float32')
def align(a,b,limit):
    """Dynamic alignment of two sequences of unit vectors. Returns gaps: parts of one copy with no match in the other."""
    S=(a@b.T).astype('float64'); n,m=S.shape; G=np.zeros((n+1,m+1)); 
    for i in range(1,n+1):
        dg=G[i-1,:-1]+(S[i-1]-limit); up=G[i-1,1:]; r=np.maximum(dg,up); acc=np.maximum.accumulate(np.r_[0.,r]); G[i]=acc
    i,j=n,m; hit=[]
    while i and j:
        if abs(G[i,j]-(G[i-1,j-1]+S[i-1,j-1]-limit))<1e-6 and S[i-1,j-1]>limit: hit.append((i-1,j-1)); i-=1;j-=1
        elif G[i-1,j]>=G[i,j-1]: i-=1
        else: j-=1
    hit=hit[::-1]
    def gaps(n,k):
        u=set(k); o=[]; s=None
        for q in range(n+1):
            if q<n and q not in u: s=q if s is None else s
            elif s is not None: o.append((s,q)); s=None
        return o
    return hit,gaps(n,[h[0] for h in hit]),gaps(m,[h[1] for h in hit])
def unit(v): v=v.reshape(len(v),-1); v=v-v.mean(1,keepdims=True); return v/(np.linalg.norm(v,axis=1,keepdims=True)+1e-6)
def sound_print(x,sr=16000):
    from scipy.signal import stft
    f,t,Z=stft(x,sr,nperseg=1024,noverlap=1024-200,boundary=None); e=np.geomspace(150,6000,33); P=np.stack([np.log(np.abs(Z[(f>=a)&(f<b)]).mean(0)+1e-5) for a,b in zip(e[:-1],e[1:])],1); k=len(P)//10; P=P[:k*10].reshape(k,10,32); P=P-P.mean((0,1)); return unit(P)
def text(p):
    """Apple's on-device text reader. Works in Latin, Arabic, Chinese, Japanese, Korean, Cyrillic and more."""
    import io
    try:
        import Vision
        from Foundation import NSData
    except ImportError: raise FitError('Reading signs needs a Mac for now. Read the text in the picture yourself and use add_observation.') from None
    im=rgb(p,3000); b=io.BytesIO(); im.save(b,'PNG'); d=b.getvalue(); r=Vision.VNRecognizeTextRequest.alloc().init(); r.setRecognitionLevel_(0); r.setUsesLanguageCorrection_(True); r.setAutomaticallyDetectsLanguage_(True)
    h=Vision.VNImageRequestHandler.alloc().initWithData_options_(NSData.dataWithBytes_length_(d,len(d)),None); ok,e=h.performRequests_error_([r],None)
    if not ok: raise FitError('The text reader failed on that image.')
    out=[]
    for o in r.results() or []:
        c=o.topCandidates_(1)
        if c and float(c[0].confidence())>=.4: q=o.boundingBox(); out.append(dict(text=str(c[0].string()),sure=round(float(c[0].confidence()),2),box=[round(q.origin.x,3),round(1-q.origin.y-q.size.height,3),round(q.origin.x+q.size.width,3),round(1-q.origin.y,3)]))
    return out
