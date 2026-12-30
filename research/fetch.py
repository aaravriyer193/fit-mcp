"""Downloads only the approved list. Stops if the total would pass 4 GB."""
import csv,io,json,random,sys,time,zipfile,urllib.parse as q,urllib.request as u
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
D=Path('data'); UA={'User-Agent':'fit-research/0.1'}; HF='https://huggingface.co/'
def used(): return sum(p.stat().st_size for r in(D,Path('models')) for p in r.rglob('*') if p.is_file() and p.suffix not in('.npy','.pkl','.npz'))
def raw(url,t=60):
    for k in range(4):
        try: return u.urlopen(u.Request(url,headers=UA),timeout=t).read()
        except Exception as e:
            if k==3: raise
            time.sleep(3*2**k)
def save(url,p):
    p=Path(p)
    if p.exists(): return p
    if used()>3.6e9: sys.exit('download cap reached')
    p.parent.mkdir(parents=True,exist_ok=True); t=p.with_suffix(p.suffix+'.part')
    with u.urlopen(u.Request(url,headers=UA),timeout=120) as r,open(t,'wb') as f:
        while b:=r.read(1<<20): f.write(b)
    t.rename(p); return p
def models():
    save(HF+'buildborderless/CommunityForensics-DeepfakeDet-ViT/resolve/main/onnx/model_int8.onnx','models/ai_image.onnx')
    save(HF+'zeropointnine/yamnet-onnx/resolve/main/yamnet.onnx','models/yamnet.onnx')
    for n in('README.md','config.json','preprocessor_config.json'):
        try: save(HF+'buildborderless/CommunityForensics-DeepfakeDet-ViT/resolve/main/'+n,'data/notes/ai_image_'+n)
        except Exception as e: print(n,e)
    save(HF+'zeropointnine/yamnet-onnx/raw/main/README.md','data/notes/yamnet_README.md')
    save('https://raw.githubusercontent.com/tensorflow/models/master/research/audioset/yamnet/yamnet_class_map.csv','fit_mcp/yamnet_classes.csv')
def images():
    """Pick shards by listed size: stay within 290 MB in all."""
    t=json.loads(raw(HF+'api/datasets/OwensLab/CommunityForensics-Eval?blobs=true'))['siblings']; z={x['rfilename']:x['size'] for x in t if x['rfilename'].startswith('data/CompEval')}
    print('shard MB: min',min(z.values())/1e6,'max',max(z.values())/1e6); have=sum(p.stat().st_size for p in (D/'images').glob('*.parquet')); small=[k for k in z if z[k]<40e6]; random.Random(11).shuffle(small)
    for k in small:
        f=D/'images'/(k[14:19]+'.parquet')
        if f.exists() or have+z[k]>290e6: continue
        save(HF+'datasets/OwensLab/CommunityForensics-Eval/resolve/main/'+k,f); have+=z[k]
def voices():
    for i in(0,1): save(f'{HF}datasets/garystafford/deepfake-audio-detection/resolve/main/data/train-0000{i}-of-00002.parquet',f'data/voices/{i}.parquet')
def sounds():
    rows=list(csv.DictReader(io.StringIO(raw('https://raw.githubusercontent.com/karolpiczak/ESC-50/master/meta/esc50.csv').decode()))); (D/'sounds').mkdir(parents=True,exist_ok=True)
    keep={'airplane','helicopter','siren','car_horn','engine','train','church_bells','rain','thunderstorm','wind','sea_waves','dog','crickets','chirping_birds','footsteps','clapping','laughing','crying_baby','keyboard_typing','vacuum_cleaner'}
    pick=[]
    for c in sorted(keep): pick+=random.Random(c).sample([r for r in rows if r['category']==c],10)
    json.dump([{k:r[k] for k in('filename','category','fold')} for r in pick],open(D/'sounds/meta.json','w'))
    with ThreadPoolExecutor(8) as e: list(e.map(lambda r:save('https://raw.githubusercontent.com/karolpiczak/ESC-50/master/audio/'+r['filename'],D/'sounds'/r['filename']),pick))
def signed():
    t=[x for x in json.loads(raw('https://api.github.com/repos/c2pa-org/public-testfiles/git/trees/main?recursive=1'))['tree'] if x['path'].lower().endswith(('.jpg','.jpeg','.png'))]
    with ThreadPoolExecutor(8) as e: list(e.map(lambda x:save('https://raw.githubusercontent.com/c2pa-org/public-testfiles/main/'+q.quote(x['path']),D/'signed'/x['path'].replace('/','__')),t))
def speech(): save(HF+'datasets/hf-internal-testing/librispeech_asr_dummy/resolve/main/clean/validation-00000-of-00001.parquet','data/speech/libri.parquet')
def sites():
    (D/'sites').mkdir(parents=True,exist_ok=True)
    if not (D/'sites/top.txt').exists():
        z=zipfile.ZipFile(io.BytesIO(raw('https://tranco-list.eu/top-1m.csv.zip',120))); L=z.read(z.namelist()[0]).decode().split()[:100000]; (D/'sites/top.txt').write_text('\n'.join(x.split(',')[1] for x in L))
    if not (D/'sites/phish.txt').exists(): (D/'sites/phish.txt').write_text(raw('https://openphish.com/feed.txt').decode())
CITY=[(25.197,55.274),(51.501,-.124),(48.858,2.294),(40.758,-73.985),(35.659,139.700),(-33.857,151.215),(19.076,72.877),(-22.951,-43.21),(1.283,103.86),(30.044,31.236),(-33.925,18.424),(37.808,-122.41),(41.008,28.978),(52.516,13.377),(43.642,-79.387),(55.753,37.621),(-34.603,-58.381),(13.746,100.534),(59.913,10.752),(24.454,54.377)]
def photos():
    out=[]
    def city(c):
        got=[]
        for off in(0,):
            p=dict(action='query',format='json',generator='geosearch',ggscoord=f'{c[0]}|{c[1]}',ggsradius=5000,ggslimit=120,ggsnamespace=6,prop='imageinfo|coordinates',colimit='max',iiprop='url|metadata|extmetadata|mime',iiurlwidth=800)
            pages={}; cont={}
            for _ in range(8):
                j=json.loads(raw('https://commons.wikimedia.org/w/api.php?'+q.urlencode({**p,**cont}))); 
                for k,v in j.get('query',{}).get('pages',{}).items(): pages.setdefault(k,{}).update({a:b for a,b in v.items() if b})
                if 'continue' not in j: break
                cont=j['continue']
            for v in pages.values():
                i=(v.get('imageinfo') or [{}])[0]; m={x['name']:x['value'] for x in i.get('metadata') or []}; dt=m.get('DateTimeOriginal')
                if i.get('mime')!='image/jpeg' or not isinstance(dt,str) or not m.get('Model') or not v.get('coordinates') or not i.get('thumburl'): continue
                got.append(dict(title=v['title'],taken=dt,lat=v['coordinates'][0]['lat'],lon=v['coordinates'][0]['lon'],url=i['thumburl'],page=i.get('descriptionurl'),license=i['extmetadata'].get('LicenseShortName',{}).get('value'),artist=i['extmetadata'].get('Artist',{}).get('value','')[:200],gpstime=m.get('GPSTimeStamp'),gpsdate=m.get('GPSDateStamp')))
        random.Random(5).shuffle(got); return got[:8]
    for c in CITY:
        try: out+=city(c)
        except Exception as e: print(c,e)
    ok=[]
    for i,r in enumerate(out):
        try: r['file']=f'{i:03d}.jpg'; save(r['url'],D/'photos'/r['file']); ok.append(r); time.sleep(.3)
        except Exception as e: print('photo',i,e)
    json.dump(ok,open(D/'photos/meta.json','w'),indent=1)
if __name__=='__main__':
    for n in sys.argv[1:]: t=time.time(); globals()[n](); print(n,'done',round(time.time()-t),'s total',round(used()/1e6),'MB',flush=True)
