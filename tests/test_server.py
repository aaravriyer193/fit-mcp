"""Runs the real server over MCP with made-up media. No internet or test data needed."""
import asyncio,json,sys
import numpy as np
from PIL import Image
from mcp import Client,StdioServerParameters
from mcp.client.stdio import stdio_client
def picture(p,patch=False):
    r=np.random.default_rng(1); a=np.asarray(Image.fromarray(r.integers(0,255,(30,45,3),'uint8')).resize((900,600),Image.BICUBIC)).copy()
    for _ in range(60): x,y=r.integers(0,850),r.integers(0,550); a[y:y+30,x:x+40]=r.integers(0,255,3)
    if patch: a[200:320,300:460]=(255,60,20)
    Image.fromarray(a).save(p,quality=90)
def sound(p):
    import wave
    t=np.arange(16000*8)/16000; x=(.2*np.sin(2*np.pi*(200+30*t)*t)*32767).astype('<i2')
    with wave.open(str(p),'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(x.tobytes())
async def run(tmp):
    picture(tmp/'a.jpg'); picture(tmp/'b.jpg',True); sound(tmp/'s.wav'); (tmp/'trap.mp4').write_text(f'#EXTM3U\n#EXTINF:8,\n{tmp}/s.wav\n#EXT-X-ENDLIST\n')
    async with Client(stdio_client(StdioServerParameters(command=sys.executable,args=['-m','fit_mcp.server'],env={'FIT_CASES':str(tmp/'cases'),'PATH':__import__('os').environ['PATH']}))) as c:
        async def call(n,**k):
            r=await c.call_tool(n,k); x=r.content[0].text
            if r.is_error: return 'ERROR '+x
            try: return json.loads(x)
            except ValueError: return x
        assert len((await c.list_tools()).tools)==25
        o=await call('open_case',files=[str(tmp/f) for f in('a.jpg','b.jpg','s.wav','trap.mp4')],message='hi'); i=o['case_id']; assert [f['kind'] for f in o['files']]==['image','image','audio','other']
        await call('add_claims',case_id=i,claims=['Taken at 11 pm']); d=dict(case_id=i,lat=25.08,lon=55.14,local_time='2026-06-10T23:00',time_zone='Asia/Dubai',light='day',claim=1)
        await call('check_sun',**d); assert (await call('weigh_evidence',case_id=i))['verdict']=="Doesn't add up"
        await call('check_sun',**d,measurements_confirmed=True); assert (await call('weigh_evidence',case_id=i))['verdict']=='Impossible'
        await asyncio.gather(*[call('add_observation',case_id=i,what_you_see=f'Thing {n}',stance='neutral') for n in range(8)]); w=await call('weigh_evidence',case_id=i); assert len({e['n'] for e in w['evidence']})==len(w['evidence'])==10
        r=await call('compare_copies',case_id=i,first=1,second=2); assert any(b[0]<.42<b[2] and b[1]<.43<b[3] for b in r['proof']['changed_areas'])
        assert (await call('compare_copies',case_id=i,first=1,second=1))['stance']=='neutral'
        for t,k in(('check_ai_image',1),('check_ai_voice',3),('find_sounds',3),('find_tones',3),('find_audio_cuts',3),('check_file_info',1),('check_content_credentials',1)): assert not str(await call(t,case_id=i,file=k)).startswith('ERROR'),t
        assert (await call('check_copycat_address',case_id=i,address='dubaipolice-fines.com'))['strength']=='strong'
        assert (await call('check_copycat_address',case_id=i,address='google.com'))['stance']=='neutral'
        assert 'Impossible' in await call('write_report',case_id=i)
        for bad in(('weigh_evidence',dict(case_id='../../etc')),('open_case',dict(files=['/nope'])),('check_ai_image',dict(case_id=i,file=3))): assert str(await call(bad[0],**bad[1])).startswith('ERROR')
        await call('delete_case',case_id=i); assert str(await call('weigh_evidence',case_id=i)).startswith('ERROR')
def test_server(tmp_path): asyncio.run(run(tmp_path))
