"""Heavy checks run here, one at a time, in a process that ends when the check does. All its memory goes back to the computer."""
import contextlib,json,subprocess,sys,tempfile,threading
from pathlib import Path
try: import fcntl
except ImportError: fcntl=None
from .core import ROOT,FitError
_one=threading.Lock()
@contextlib.contextmanager
def _model():
    """One heavy check at a time on this computer, even when several processes use F.I.T."""
    with open(Path(tempfile.gettempdir())/'fit-model.lock','a') as f:
        if fcntl: fcntl.flock(f,fcntl.LOCK_EX)
        yield
def ai_image(p):
    from .look import rgb,ai_image as f
    return f(rgb(p))
def signs(p):
    from .look import text
    return text(p)
def pictures(a,b):
    from .look import rgb,compare
    return compare(rgb(a),rgb(b))
def recordings(a,b,video):
    from . import look; from .listen import audio
    o={}; R={}
    if video: o['picture']=(look.unit(look.frames(a,secs=300)),look.unit(look.frames(b,secs=300)),.5,.8)
    try: o['sound']=(look.sound_print(audio(a,300)),look.sound_print(audio(b,300)),.125,.6)
    except FitError:
        if not video: raise
    for k,(A,B,step,lim) in o.items():
        if len(A)<4 or len(B)<4: continue
        h,x,y=look.align(A,B,lim); f=lambda g:[[round(s*step,1),round(e*step,1)] for s,e in g if (e-s)*step>=1]; R[k]=dict(matched_share=round(len(h)/max(1,min(len(A),len(B))),2),only_in_first=f(x)[:12],only_in_second=f(y)[:12])
    if not R: raise FitError('Those files are too short to compare.')
    return R
def sounds(p):
    from .listen import audio,sounds as f
    return f(audio(p))
def ai_voice(p):
    from .listen import audio,ai_voice as f
    return f(audio(p,120))
def cuts(p):
    from .listen import audio,cuts as f
    return f(audio(p))
def tones(p):
    from .listen import audio,tones as f
    return f(audio(p,sr=4000))
def transcript(p,language):
    from .listen import transcript as f
    return f(p,language)
JOBS=dict(ai_image=ai_image,signs=signs,pictures=pictures,recordings=recordings,sounds=sounds,ai_voice=ai_voice,cuts=cuts,tones=tones,transcript=transcript)
def work(job,*args):
    with _one,_model():
        try: r=subprocess.run([sys.executable,'-m','fit_mcp.worker'],input=json.dumps([job,[str(a) if hasattr(a,'parts') else a for a in args]]).encode(),capture_output=True,cwd=ROOT,timeout=900)
        except subprocess.TimeoutExpired: raise FitError('That took longer than 15 minutes. Try a shorter file.') from None
    try: j=json.loads(r.stdout.splitlines()[-1])
    except (IndexError,ValueError): raise FitError('That check stopped unexpectedly. The file may be too large or damaged.') from None
    if 'error' in j: raise FitError(j['error'])
    return j['ok']
if __name__=='__main__':
    job,args=json.loads(sys.stdin.read())
    try: o=dict(ok=JOBS[job](*args))
    except FitError as e: o=dict(error=str(e))
    except Exception as e: o=dict(error=f'That check failed ({type(e).__name__}).')
    print(json.dumps(o))
