"""Downloads the models F.I.T. needs, and checks each one. Run once: python -m fit_mcp.setup"""
import hashlib,shutil,sys,urllib.request as u
from .core import MODELS
R='https://github.com/aaravriyer193/fit-mcp/releases/download/v0.1.0/'; H='https://huggingface.co/'
FILES={'ai_image.onnx':(H+'buildborderless/CommunityForensics-DeepfakeDet-ViT/resolve/main/onnx/model_int8.onnx','968f113f1107d58bfc73444b6e87020e2d541780ad43b7a1ac3e3b18b86c2bbd'),'yamnet.onnx':(H+'zeropointnine/yamnet-onnx/resolve/main/yamnet.onnx','1510041dce24a2e9e84ec546807ac408ae496da6d1ed41bc3ccba649623f8e19'),'voice_features_int8.onnx':(R+'voice_features_int8.onnx','49e827a44b44750bdb8ebce53cf984b0dbe16760c48811bc62fc7d0d18a6b177')}
def digest(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    MODELS.mkdir(exist_ok=True)
    for n,(url,sha) in FILES.items():
        p=MODELS/n
        if p.exists() and digest(p)==sha: print('ready   ',n); continue
        print('fetching',n,flush=True); t=p.with_suffix('.part')
        with u.urlopen(u.Request(url,headers={'User-Agent':'fit-mcp-setup'}),timeout=120) as r,open(t,'wb') as f: shutil.copyfileobj(r,f,1<<20)
        if digest(t)!=sha: t.unlink(); sys.exit(f'{n} did not match its expected checksum, so it was not installed.')
        t.replace(p)
    if '--no-speech' not in sys.argv:
        print('fetching Whisper small, about 480 MB (skip with --no-speech)',flush=True); from faster_whisper import download_model; download_model('small')
    print('ffmpeg  ','ready' if shutil.which('ffmpeg') and shutil.which('ffprobe') else 'MISSING. Install it first, for example: brew install ffmpeg'); print('Done.')
if __name__=='__main__': main()
