"""End to end over a real stdio MCP connection, with peak memory of the server process."""
import asyncio,json,os,sys,threading,time,psutil,tempfile,subprocess,io
from pathlib import Path
from mcp import Client,StdioServerParameters
from mcp.client.stdio import stdio_client
T=Path(tempfile.mkdtemp()); peak={'mb':0}; stage={}; cur=['start']
def watch():
    me=psutil.Process()
    while True:
        tot=0
        for c in me.children(recursive=True):
            try:
                if 'fit_mcp' in ' '.join(c.cmdline()): tot+=c.memory_info().rss/1e6
            except psutil.Error: pass
        peak['mb']=max(peak['mb'],tot); stage[cur[0]]=max(stage.get(cur[0],0),tot); time.sleep(.03)
def media():
    import pyarrow.parquet as pq
    from PIL import Image
    v=pq.read_table('data/voices/1.parquet').slice(5,1).to_pylist()[0]; (T/'voice.flac').write_bytes(v['audio']['bytes'])
    P=json.load(open('data/photos/meta.json')); Image.open('data/photos/'+P[55]['file']).save(T/'pier.jpg'); a=Image.open(T/'pier.jpg').convert('RGB'); a.paste(Image.new('RGB',(120,90),(200,30,30)),(300,200)); a.save(T/'edited.jpg',quality=75)
    subprocess.run(f'ffmpeg -y -v error -f lavfi -i testsrc2=s=320x180:d=14:r=10 -f lavfi -i "aevalsrc=0.2*sin(2*PI*(200+40*t)*t):d=14:s=16000" -shortest -pix_fmt yuv420p {T}/a.mp4 && ffmpeg -y -v error -i {T}/a.mp4 -vf "select=\'not(between(t,5,8))\',setpts=N/10/TB" -af "aselect=\'not(between(t,5,8))\',asetpts=N/SR/TB" {T}/b.mp4',shell=True,check=True)
    (T/'trap.mp4').write_text(f'#EXTM3U\n#EXT-X-TARGETDURATION:10\n#EXTINF:10,\n{T}/a.mp4\n#EXT-X-ENDLIST\n'); (T/'note.txt').write_text('hi')
async def go():
    media(); threading.Thread(target=watch,daemon=True).start(); out=[]
    async with Client(stdio_client(StdioServerParameters(command='.venv/bin/python',args=['-m','fit_mcp.server'],cwd=os.getcwd(),env={**os.environ,'FIT_CASES':str(T/'cases')}))) as c:
        async def call(n,ok=True,**k):
            cur[0]=n; t=time.time(); r=await c.call_tool(n,k); x=r.content[0].text if r.content else ''; good=(not r.is_error)==ok; out.append((n,good)); print('ok ' if good else 'BAD',f'{time.time()-t:5.1f}s',n,x[:170].replace('\n',' '),flush=True); 
            try: return json.loads(x)
            except ValueError: return x
        o=await call('open_case',files=[str(T/f) for f in('pier.jpg','edited.jpg','voice.flac','a.mp4','b.mp4')],message='Pier 39, San Francisco. Pay at https://dubaipolice-fines.example-site.com'); i=o['case_id']; print([f['kind'] for f in o['files']])
        await call('add_claims',case_id=i,claims=['Filmed at Pier 39 in San Francisco','Taken at 11 pm']); await call('suggest_checks',case_id=i); await call('find_place',name='Pier 39, San Francisco')
        await call('check_sun',case_id=i,lat=37.8087,lon=-122.4098,local_time='2026-06-10T23:00',time_zone='America/Los_Angeles',light='day',claim=2); w=await call('weigh_evidence',case_id=i); print('   verdict:',w['verdict']); out.append(('strong, not hard',w['verdict']=="Doesn't add up"))
        await call('check_sun',case_id=i,lat=37.8087,lon=-122.4098,local_time='2026-06-10T23:00',time_zone='America/Los_Angeles',light='day',claim=2,measurements_confirmed=True); w=await call('weigh_evidence',case_id=i); print('   verdict:',w['verdict']); out.append(('confirmed is impossible',w['verdict']=='Impossible'))
        await call('check_weather',case_id=i,lat=37.8,lon=-122.4,local_time='2026-06-10T13:00',time_zone='America/Los_Angeles',seen='rain'); await call('check_file_info',case_id=i,file=1); await call('check_content_credentials',case_id=i,file=1); await call('check_ai_image',case_id=i,file=1); await call('read_signs',case_id=i,file=1)
        r=await call('compare_copies',case_id=i,first=1,second=2); print('   ',r['proof'].get('changed_areas')); r=await call('compare_copies',case_id=i,first=4,second=5); print('   ',r['finding'],{k:v for k,v in r['proof'].items() if k in('picture','sound')})
        await call('check_ai_voice',case_id=i,file=3); await call('find_sounds',case_id=i,file=3); await call('transcribe',case_id=i,file=3); await call('find_audio_cuts',case_id=i,file=4); await call('find_tones',case_id=i,file=3)
        await call('check_website_age',case_id=i,address='example.com'); await call('check_copycat_address',case_id=i,address='dubaipolice-fines.com'); await call('check_reported_site',case_id=i,address='example.com'); await call('find_related_sites',case_id=i,address='example.com'); await call('add_observation',case_id=i,what_you_see='The flags say Pier 39.',stance='supports',claim=1)
        rep=await call('write_report',case_id=i); print(rep[:900])
        await call('check_ai_image',ok=False,case_id=i,file=3); await call('check_ai_image',ok=False,case_id=i,file=99); await call('weigh_evidence',ok=False,case_id='../../etc'); await call('open_case',ok=False,files=['/nope.jpg']); await call('check_sun',ok=False,case_id=i,lat=1,lon=1,local_time='yesterday',time_zone='Asia/Dubai',light='day'); await call('check_copycat_address',ok=False,case_id=i,address='not a site')
        t=await call('open_case',files=[str(T/'trap.mp4'),str(T/'note.txt')]); print('   trap kinds',[f['kind'] for f in t['files']]); out.append(('playlist trap refused',t['files'][0]['kind']=='other')); await call('delete_case',case_id=i); await call('weigh_evidence',ok=False,case_id=i)
        cur[0]='idle'; stage.pop('idle',None); await asyncio.sleep(1)
    bad=[n for n,g in out if not g]; print('checks',len(out),'failed',bad); print('peak MB',round(peak['mb']),{k:round(v) for k,v in sorted(stage.items(),key=lambda a:-a[1])[:12]}); json.dump(dict(checks=len(out),failed=bad,peak_mb=round(peak['mb']),by_tool={k:round(v) for k,v in stage.items()}),open('results/mcp.json','w'),indent=1)
asyncio.run(go())
