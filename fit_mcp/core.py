"""Cases, evidence cards and the fixed verdict rules."""
import contextlib,hashlib,json,os,re,secrets,shutil,subprocess,threading,time
try: import fcntl
except ImportError: fcntl=None
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent; CASES=Path(os.environ.get('FIT_CASES',ROOT/'cases')); MODELS=ROOT/'models'; MAX=500_000_000
GROUPS=('look','listen','place','time','source','links','observed')
FMT='aac,ac3,aiff,amr,asf,avi,caf,flac,flv,gif,matroska,webm,mov,mp4,m4a,3gp,3g2,mj2,mp3,mpeg,mpegts,ogg,wav,w64'
INPUT=['-protocol_whitelist','file,pipe','-format_whitelist',FMT]
class FitError(ValueError): pass
def run(args,data=None,timeout=180):
    p=subprocess.run(args,input=data,capture_output=True,timeout=timeout)
    if p.returncode: raise FitError('Could not read that media file: '+p.stderr.decode(errors='replace').strip()[-160:])
    return p.stdout
def _dir(cid):
    if not re.fullmatch(r'[0-9a-f]{10}',cid or ''): raise FitError('Unknown case id.')
    d=CASES/cid
    if not (d/'case.json').exists(): raise FitError('Unknown case id.')
    return d
def read(cid): return json.loads((_dir(cid)/'case.json').read_text())
def write(c):
    p=CASES/c['id']/'case.json'; t=p.with_suffix('.tmp'); t.write_text(json.dumps(c,indent=1,ensure_ascii=False)); t.replace(p)
def probe(p):
    try: j=json.loads(run(['ffprobe','-v','error',*INPUT,'-show_format','-show_streams','-of','json','file:'+str(p)],timeout=30))
    except (FitError,subprocess.TimeoutExpired): return None
    return j
def kind(p):
    from PIL import Image
    try:
        import pillow_heif; pillow_heif.register_heif_opener()
        with Image.open(p) as i:
            if not getattr(i,'is_animated',False): return 'image'
    except Exception: pass
    s={x.get('codec_type') for x in (probe(p) or {}).get('streams',[]) if not x.get('disposition',{}).get('attached_pic')}
    return 'video' if 'video' in s else 'audio' if 'audio' in s else 'other'
def open_case(paths,text):
    if not paths and not text.strip(): raise FitError('Give at least one file or some text.')
    if len(paths)>12: raise FitError('Use at most 12 files per case.')
    if paths and not(shutil.which('ffmpeg') and shutil.which('ffprobe')): raise FitError('ffmpeg is not installed. See the README.')
    cid=secrets.token_hex(5); d=CASES/cid; d.mkdir(parents=True,mode=0o700); fs=[]
    try:
        for i,q in enumerate(paths):
            s=Path(q).expanduser()
            if not s.is_file(): raise FitError(f'File not found: {q}')
            if s.stat().st_size>MAX: raise FitError(f'Over 500 MB: {s.name}')
            t=d/f'file{i+1}{s.suffix.lower()[:8]}'; shutil.copyfile(s,t); h=hashlib.file_digest(open(t,'rb'),'sha256').hexdigest(); fs.append(dict(n=i+1,name=s.name,stored=t.name,kind=kind(t),bytes=t.stat().st_size,sha256=h))
        c=dict(id=cid,opened=time.strftime('%Y-%m-%dT%H:%M:%S%z'),text=text[:20000],files=fs,claims=[],evidence=[],verdict=None); write(c); return c
    except BaseException: shutil.rmtree(d,ignore_errors=True); raise
def file(cid,n,kinds=None):
    c=read(cid)
    for f in c['files']:
        if f['n']==n:
            if kinds and f['kind'] not in kinds: raise FitError(f"File {n} is {f['kind']}; this check needs {' or '.join(kinds)}.")
            return _dir(cid)/f['stored'],f
    raise FitError(f'No file {n} in this case.')
_t=threading.RLock()
@contextlib.contextmanager
def lock():
    """One writer at a time, across threads and processes, so checks running side by side never lose evidence."""
    CASES.mkdir(parents=True,exist_ok=True)
    with _t,open(CASES/'.lock','w') as f:
        if fcntl: fcntl.flock(f,fcntl.LOCK_EX)
        yield
def card(*a,**k):
    with lock(): return _card(*a,**k)
def _card(cid,tool,group,finding,stance='neutral',strength='weak',claim=None,proof=None,limits=(),key=None):
    """stance: contradicts | supports | neutral | unknown.  strength: hard | strong | weak"""
    assert group in GROUPS and stance in('contradicts','supports','neutral','unknown') and strength in('hard','strong','weak')
    c=read(cid)
    if claim is not None and not any(x['n']==claim for x in c['claims']): raise FitError(f'No claim {claim} in this case.')
    e=dict(n=1+max([x['n'] for x in c['evidence']],default=0),tool=tool,group=group,claim=claim,finding=finding,stance=stance,strength=strength,proof=proof or {},limits=list(limits),key=key or tool)
    c['evidence'].append(e); c['verdict']=None; write(c); return e
def weigh(c):
    """Fixed rules. The newest card wins when the same check was run again on the same claim."""
    last={}
    for e in c['evidence']: last[(e['key'],e['claim'])]=e
    E=list(last.values()); bad=[e for e in E if e['stance']=='contradicts']; good=[e for e in E if e['stance']=='supports']; ran=[e for e in E if e['stance']!='unknown']
    hard=[e for e in bad if e['strength']=='hard']; strong=[e for e in bad if e['strength']=='strong']; groups={e['group'] for e in bad}
    if hard: v,w='Impossible','An exact check contradicts the claim.'
    elif strong or len(groups)>=2: v,w="Doesn't add up",'A strong clue disagrees with the claim.' if strong else 'Separate kinds of clue disagree with the claim.'
    elif bad: v,w='Not enough to tell','Only one weak clue disagrees.'
    elif len({e['group'] for e in good})>=2 and any(e['strength']!='weak' for e in good): v,w='No conflict found','Different kinds of check agree with the claim, at least one of them strongly. This does not prove it is real.'
    else: v,w='Not enough to tell','Too few useful checks could test the claim.'
    return dict(verdict=v,why=w,against=[e['n'] for e in bad],agrees=[e['n'] for e in good],useful_checks=len(ran),all_checks=len(E))
def delete(cid): shutil.rmtree(_dir(cid))
def http(url,timeout=15,limit=20_000_000):
    import ssl,truststore,urllib.request as u
    with u.urlopen(u.Request(url,headers={'User-Agent':'fit-mcp/0.1'}),timeout=timeout,context=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)) as r: return r.read(limit)
