import re
from datetime import datetime
from .core import FitError,probe
TAGS={271:'camera_make',272:'camera_model',305:'software',306:'file_changed',36867:'taken',36880:'taken_offset',36881:'taken_offset'}
def info(p,kind):
    o={}
    if kind=='image':
        from PIL import Image
        import pillow_heif; pillow_heif.register_heif_opener()
        with Image.open(p) as i:
            o.update(format=i.format,width=i.width,height=i.height); e=i.getexif(); allt={**e,**e.get_ifd(0x8769)}
            for k,v in allt.items():
                if k in TAGS and str(v).strip('\x00 '): o[TAGS[k]]=str(v).strip('\x00 ')[:120]
            g=e.get_ifd(0x8825)
            try:
                f=lambda v,r:(float(v[0])+float(v[1])/60+float(v[2])/3600)*(-1 if r in('S','W') else 1); la,lo=f(g[2],g[1]),f(g[4],g[3])
                if (la or lo) and abs(la)<=90 and abs(lo)<=180: o.update(lat=round(la,5),lon=round(lo,5))
            except Exception: pass
            t=' '.join(str(v)[:3000] for k,v in i.info.items() if k in('parameters','prompt','workflow','Software','Comment','comment','Description','Title'))
            if re.search(r'Steps: \d+|"class_type"|Sampler:|sd-metadata|invokeai|Midjourney|DALL|Stable Diffusion|--v \d',t): o['ai_settings']=t[:300]
            x=i.info.get('xmp') or i.info.get('XML:com.adobe.xmp') or b''; x=x.decode(errors='replace') if isinstance(x,bytes) else str(x)
            m=re.search(r'digitalsourcetype/(\w+)',x); 
            if m: o['source_type']=m[1]
            m=re.search(r'CreatorTool(?:>|=")([^<"]+)',x)
            if m and 'software' not in o: o['software']=m[1][:120]
    elif kind in('video','audio'):
        j=probe(p) or {}; f=j.get('format',{}); T={k.lower():v for k,v in (f.get('tags') or {}).items()}; o.update(format=f.get('format_name'),seconds=round(float(f.get('duration') or 0),1))
        for a,b in(('creation_time','taken'),('com.apple.quicktime.creationdate','taken'),('com.apple.quicktime.model','camera_model'),('com.apple.quicktime.software','software'),('encoder','software'),('encoded_by','software')):
            if T.get(a): o[b]=str(T[a])[:120]
        m=re.match(r'([+-]\d+\.?\d*)([+-]\d+\.?\d*)',T.get('location') or T.get('com.apple.quicktime.location.iso6709') or '')
        if m: o.update(lat=float(m[1]),lon=float(m[2]))
    else: raise FitError('This check needs an image, video or sound file.')
    return o
def taken(o):
    s=o.get('taken')
    if not s: return None,False
    s=re.sub(r'^(\d{4}):(\d\d):(\d\d) ',r'\1-\2-\3T',s)
    off=o.get('taken_offset')
    if off and re.fullmatch(r'[+-]\d\d:\d\d',off) and not re.search(r'[+-]\d\d:?\d\d$|Z$',s): s+=off
    try: t=datetime.fromisoformat(s.replace('Z','+00:00'))
    except ValueError: return None,False
    return (t,t.tzinfo is not None) if t.year>1990 else (None,False)
AITYPES=('trainedAlgorithmicMedia','compositeWithTrainedAlgorithmicMedia','algorithmicMedia')
def altered(r):
    """True only for a real mismatch. An old file layout or an expired or unknown signer is not evidence of tampering."""
    return bool(not r.get('old_format') and [x for x in r.get('problems',[]) if x and ('mismatch' in x.lower() or 'invalid' in x.lower())])
def credentials(p):
    import c2pa,json
    try: r=c2pa.Reader(str(p))
    except Exception as e:
        if 'ManifestNotFound' in type(e).__name__ or 'ManifestNotFound' in str(e) or 'no JUMBF' in str(e) or 'not supported' in str(e).lower() or 'NotSupported' in type(e).__name__: return None
        return dict(state='Unreadable',problem=str(e)[:200])
    j=json.loads(r.json()); m=(j.get('manifests') or {}).get(j.get('active_manifest')) or {}; s=json.dumps(j); st=j.get('validation_state'); V=j.get('validation_status') or []; bad=[x.get('code') for x in V]; layout=any('exclusion' in (x.get('explanation') or '') for x in V)
    return dict(state=st,problems=bad[:10],old_format=layout,signed_by=(m.get('signature_info') or {}).get('issuer'),signed_at=(m.get('signature_info') or {}).get('time'),made_with=m.get('claim_generator') or (m.get('claim_generator_info') or [{}])[0].get('name'),ai_marked=[t for t in AITYPES if '/'+t in s],steps=sorted(set(re.findall(r'"action": ?"(c2pa\.[\w.]+)"',s)))[:12])
