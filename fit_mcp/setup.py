"""Downloads the models F.I.T. needs, and checks each one. Run once: python -m fit_mcp.setup"""
import hashlib,shutil,sys,time,urllib.request as u
from urllib.error import HTTPError
from .core import MODELS
R='https://github.com/aaravriyer193/fit-mcp/releases/download/v0.1.0/'; H='https://huggingface.co/'
FILES={'ai_image.onnx':(H+'buildborderless/CommunityForensics-DeepfakeDet-ViT/resolve/main/onnx/model_int8.onnx','968f113f1107d58bfc73444b6e87020e2d541780ad43b7a1ac3e3b18b86c2bbd'),'yamnet.onnx':(H+'zeropointnine/yamnet-onnx/resolve/main/yamnet.onnx','1510041dce24a2e9e84ec546807ac408ae496da6d1ed41bc3ccba649623f8e19'),'voice_features_int8.onnx':(R+'voice_features_int8.onnx','49e827a44b44750bdb8ebce53cf984b0dbe16760c48811bc62fc7d0d18a6b177')}
def digest(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def fetch(url,t,tries=8):
    """Picks up where it stopped if the connection drops."""
    for k in range(tries):
        have=t.stat().st_size if t.exists() else 0; h={'User-Agent':'fit-mcp-setup'}|({'Range':f'bytes={have}-'} if have else {})
        try:
            with u.urlopen(u.Request(url,headers=h),timeout=60) as r:
                want=int(r.headers.get('Content-Length') or 0)+(have if r.status==206 else 0)
                with open(t,'ab' if r.status==206 else 'wb') as f: shutil.copyfileobj(r,f,1<<20)
            if not want or t.stat().st_size>=want: return
        except HTTPError as e:
            if e.code==416: return
            if e.code<500 and e.code!=429: sys.exit(f'Download failed: {url} (error {e.code})')
        except OSError: pass
        print(f'  connection dropped, trying again ({k+1})',flush=True); time.sleep(min(20,2*k+1))
    sys.exit('The download kept dropping. Run setup again to carry on from here.')
def main():
    MODELS.mkdir(exist_ok=True)
    for n,(url,sha) in FILES.items():
        p=MODELS/n
        if p.exists() and digest(p)==sha: print('ready   ',n); continue
        print('fetching',n,flush=True); t=p.with_suffix('.part'); fetch(url,t)
        if digest(t)!=sha: t.unlink(); sys.exit(f'{n} did not match its expected checksum, so it was not installed.')
        t.replace(p)
    if '--no-speech' not in sys.argv:
        print('fetching Whisper small, about 480 MB (skip with --no-speech)',flush=True); from faster_whisper import download_model; download_model('small')
    print('ffmpeg  ','ready' if shutil.which('ffmpeg') and shutil.which('ffprobe') else 'MISSING. Install it first, for example: brew install ffmpeg'); print('Done.')
if __name__=='__main__': main()
