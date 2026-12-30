import zipfile,tarfile,glob,json,random,pickle,subprocess,tempfile,csv,io,urllib.request as u
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
r=random.Random(12); R=[]
z=zipfile.ZipFile('data/v2/el_en.zip'); n=[x for x in z.namelist() if x.endswith('.mp3')]; R+=[(x.split('/')[-1],1,'eleven_a',z.read(x)) for x in n]
for f in sorted(glob.glob('data/v2/laion/*.tar')):
    t=tarfile.open(f)
    for m in t.getmembers():
        if m.name.endswith('.mp3'): R.append((m.name,1,'eleven_b_'+m.name.split('-')[3],t.extractfile(m).read()))
for l in('ar_eg','hi_in','ur_pk'):
    t=tarfile.open(f'data/v2/fleurs_{l}.tar.gz'); R+=[(m.name,0,'fleurs_'+l,t.extractfile(m).read()) for m in t.getmembers() if m.name.endswith('.wav')]
T=Path(tempfile.mkdtemp())
def say(a):
    v,i,x=a; f=T/f'{v}{i}.wav'; subprocess.run(['say','-v',v,'-r',str(150+(i*7)%60),'-o',str(f),'--data-format=LEI16@22050',x],check=True,timeout=60); return (f.name,1,'mac_'+v,f.read_bytes())
J=[]
for l,vs in(('ar_eg',['Majed']),('hi_in',['Lekha'])):
    s=u.urlopen(f'https://huggingface.co/datasets/google/fleurs/resolve/main/data/{l}/dev.tsv',timeout=60).read().decode(); X=list({x.split('\t')[2] for x in s.splitlines() if x.count('\t')>=3}); r.shuffle(X); J+=[(v,i,x) for v in vs for i,x in enumerate(X[:130])]
with ThreadPoolExecutor(4) as e: R+=list(e.map(say,J))
import collections; print(len(R),collections.Counter(x[2] for x in R)); pickle.dump(R,open('data/v2/clips.pkl','wb'))
