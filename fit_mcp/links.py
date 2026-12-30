"""Public records about web addresses. Never opens the website itself."""
import json,re,time,unicodedata,urllib.parse as q,urllib.error
from datetime import datetime,timezone
from functools import lru_cache
from .core import FitError,http,ROOT
import tldextract
EX=tldextract.TLDExtract(suffix_list_urls=(),include_psl_private_domains=True); EX2=tldextract.TLDExtract(suffix_list_urls=())
BRANDS={ 'dubaipolice':'dubaipolice.gov.ae','emiratespost':'emiratespost.ae','emiratesnbd':'emiratesnbd.com','bankfab':'bankfab.com','adcb':'adcb.com','mashreq':'mashreq.com','dubaiislamic':'dib.ae','etisalat':'etisalat.ae','dewa':'dewa.gov.ae','uaepass':'uaepass.ae','salik':'salik.ae','aramex':'aramex.com','noon':'noon.com','careem':'careem.com','talabat':'talabat.com','paypal':'paypal.com','netflix':'netflix.com','amazon':'amazon.com','apple':'apple.com','icloud':'icloud.com','microsoft':'microsoft.com','office365':'office.com','outlook':'outlook.com','google':'google.com','gmail':'gmail.com','facebook':'facebook.com','instagram':'instagram.com','whatsapp':'whatsapp.com','telegram':'telegram.org','roblox':'roblox.com','steamcommunity':'steamcommunity.com','coinbase':'coinbase.com','binance':'binance.com','metamask':'metamask.io','ledger':'ledger.com','trezor':'trezor.io','kraken':'kraken.com','uniswap':'uniswap.org','trustwallet':'trustwallet.com','dhl':'dhl.com','fedex':'fedex.com','usps':'usps.com','linkedin':'linkedin.com','docusign':'docusign.com','dropbox':'dropbox.com','wellsfargo':'wellsfargo.com','chase':'chase.com','hsbc':'hsbc.com','santander':'santander.com','revolut':'revolut.com','wise':'wise.com','booking':'booking.com','airbnb':'airbnb.com','spotify':'spotify.com','discord':'discord.com','youtube':'youtube.com','tiktok':'tiktok.com','twitter':'twitter.com','ebay':'ebay.com','allegro':'allegro.pl','shopify':'shopify.com','adobe':'adobe.com','okta':'okta.com','xfinity':'xfinity.com','att':'att.com','verizon':'verizon.com','bankofamerica':'bankofamerica.com','mercadolibre':'mercadolibre.com','postalservice':'usps.com','creditagricole':'credit-agricole.fr','americanexpress':'americanexpress.com','capitalone':'capitalone.com','swisscom':'swisscom.ch','correos':'correos.es','royalmail':'royalmail.com','evri':'evri.com','dpd':'dpd.com','ameli':'ameli.fr','phantom':'phantom.app','opensea':'opensea.io','bitget':'bitget.com','bybit':'bybit.com','kucoin':'kucoin.com','emiratesid':'icp.gov.ae','emirates':'emirates.com','etihad':'etihad.com','rakbank':'rakbank.ae','dubaipay':'dubaipay.gov.ae'}
OWNED={'tiktokcdn.com','tiktokcdn-eu.com','tiktokcdn-eu.net','tiktokcdn-us.com','tiktokv.com','tiktokrow-cdn.com','microsoftonline.com','cloud.microsoft','myshopify.com','shopifysvc.com','shopifycloud.com','shopifycdn.com','wellsfargomedia.com','dropbox-dns.com','dropboxusercontent.com','hicloud.com','hicloudcam.com','qcloud.com','pcloud.com','icloud-content.com','googleapis.com','googleusercontent.com','googlevideo.com','googlesyndication.com','googletagmanager.com','google-analytics.com','googleadservices.com','amazonaws.com','amazon-adsystem.com','youtube-nocookie.com','applemusic.com','apple-dns.net','facebook.net','whatsapp.net','netflix.net','spotifycdn.com','discordapp.com','discordapp.net','linkedin-ei.com','ebaystatic.com','twitch.tv','steamstatic.com','cloudflare.com'}
SAFE_WORDS={'noon','wise','chase','apple','booking','ledger','office365','att','dib','outlook','discord','salik','dewa','target','google','amazon','twitter','telegram','icloud','emirates','phantom','evri','dpd','ameli','correos','postalservice','revolut','etihad'}
BAIT=('login','signin','sign-in','verify','secure','account','update','wallet','support','bonus','claim','airdrop','gift','unlock','recover','confirm','billing','payment','refund','delivery','fine','fines','auth','connect','restore','helpdesk','service')
MAP=str.maketrans({'0':'o','1':'l','3':'e','4':'a','5':'s','7':'t','8':'b','@':'a','а':'a','е':'e','о':'o','р':'p','с':'c','х':'x','у':'y','і':'i','ӏ':'l','ԁ':'d','ո':'n','ɡ':'g','ν':'v'})
def host(s):
    s=s.strip().replace('hxxp','http').replace('[.]','.'); s=s if '//' in s else '//'+s
    try: h=(q.urlsplit(s).hostname or '').rstrip('.').lower()
    except ValueError: raise FitError('That is not a web address.')
    try: h.encode('idna')
    except UnicodeError: pass
    if not re.fullmatch(r'[\w.-]{3,253}',h) or '.' not in h: raise FitError('That is not a web address.')
    return h
def reg(h,private=False):
    e=(EX if private else EX2)(h); return f'{e.domain}.{e.suffix}' if e.domain and e.suffix else h
def lev(a,b):
    p2=None;p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        c=[i]
        for j,y in enumerate(b,1):
            v=min(p[j]+1,c[-1]+1,p[j-1]+(x!=y))
            if i>1 and j>1 and x==b[j-2] and a[i-2]==y: v=min(v,p2[j-2]+1)
            c.append(v)
        p2,p=p,c
    return p[-1]
def uni(h):
    out=[]
    for l in h.split('.'):
        try: out.append(l.encode().decode('idna') if l.startswith('xn--') else l)
        except UnicodeError: out.append(l)
    return '.'.join(out)
def plain(s): return unicodedata.normalize('NFKD',s).encode('utf-8').decode().translate(MAP)
def lookalike(h):
    """Returns (score 0-3, brand, reason). 2+ is worth a warning."""
    r=reg(h); full=uni(h); e=EX2(h); name=e.domain; labels=[x for x in re.split(r'[.-]',full.removesuffix('.'+e.suffix)) if x]; best=(0,None,None)
    if r in BRANDS.values() or r in OWNED: return best
    bait=any(b in full for b in BAIT)
    joined=[re.sub(r'[^\w]','',x) for x in full.removesuffix('.'+e.suffix).split('.')]; labels=labels+[x for x in joined if x not in labels]
    for b,site in BRANDS.items():
        if name==b:
            if best[0]<1: best=(1,site,f'It uses the name “{b}” with a different ending from {site}, which can be a real regional site or a copy')
            continue
        for l in labels:
            pl=''.join(ch for ch in plain(l) if not unicodedata.combining(ch))
            if l!=b and pl==b: c=(3,site,f'“{l}” uses swapped characters to look like “{b}”')
            elif l==b: c=(3 if b not in SAFE_WORDS or bait else 1,site,f'It uses the name “{b}” but is not {site}')
            elif len(b)>=6 and l!=b and (b not in SAFE_WORDS or bait) and lev(pl,b)==1 and abs(len(pl)-len(b))<=1: c=(3 if bait else 2,site,f'“{l}” is one letter away from “{b}”')
            elif len(b)>=6 and b in pl and b not in SAFE_WORDS: c=(3 if bait else 2,site,f'It has “{b}” inside its name but is not {site}')
            else: continue
            if c[0]>best[0]: best=c
    return best
def free_host(h):
    """Free hosting where anyone can make an address in seconds. A plain fact, not a warning."""
    a,b=reg(h,True),reg(h); return b if a!=b else None
def rdap(d):
    try: j=json.loads(http('https://rdap.org/domain/'+q.quote(d)))
    except urllib.error.HTTPError as e:
        if e.code==404: return None
        raise FitError(f'The website registry did not answer (error {e.code}).')
    ev={x['eventAction']:x['eventDate'] for x in j.get('events',[]) if 'eventDate' in x}; reg_=ev.get('registration')
    who=next((next((v[3] for v in (n.get('vcardArray') or [0,[]])[1] if v[0]=='fn'),None) for n in j.get('entities',[]) if 'registrar' in n.get('roles',[])),None)
    return dict(registered=reg_,registrar=who,status=j.get('status')) if reg_ else None
def days(s,ref=None): return ((ref or datetime.now(timezone.utc))-datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(timezone.utc)).days
def related(d):
    j=json.loads(http('https://crt.sh/?'+q.urlencode(dict(q=d,output='json',exclude='expired')),timeout=25) or b'[]'); names=set(); first=None
    for x in j[:3000]:
        for n in (x.get('name_value') or '').split('\n'):
            n=n.strip().lower().removeprefix('*.')
            if '.' in n and '@' not in n: names.add(n)
        t=x.get('not_before'); first=min(first,t) if first and t else first or t
    own=sorted(n for n in names if reg(n,True)==reg(d,True)); other=sorted({reg(n,True) for n in names}-{reg(d,True)}); return own,other,first
_feed={'t':0,'s':[]}
def reported(h,r):
    if time.time()-_feed['t']>3600: _feed.update(s=http('https://openphish.com/feed.txt').decode(errors='replace').split(),t=time.time())
    hs=[host(x) for x in _feed['s'] if '//' in x]; p=reg(h,True)
    return dict(exact=h in hs,same_site=sum(reg(x,True)==p for x in hs),listed=len(hs))
DIM=1<<18
def feats(h):
    """Letter patterns of the name someone chose: the free address label, or the registered name. Being on a free host, or having a subdomain, is not a feature."""
    import zlib
    fh=free_host(h); e=EX(h); body=uni(e.domain) if fh else uni(EX2(h).domain); t='^'+body+'$'; o={f'{n}:{t[i:i+n]}' for n in(2,3,4,5) for i in range(len(t)-n+1)}
    d=sum(c.isdigit() for c in body); o|={f'len{min(8,len(body)//5)}',f'dash{min(4,body.count("-"))}',f'dig{min(5,d)}',f'mix{min(4,len(re.findall("[a-z][0-9]|[0-9][a-z]",body)))}'}
    if not fh: o.add('end.'+EX2(h).suffix)
    return sorted({zlib.crc32(x.encode())%DIM for x in o})
@lru_cache
def _names():
    import numpy as np
    from .core import MODELS
    z=np.load(MODELS/'site_names.npz'); return {k:(z[k+'_w'].astype('float32'),float(z[k+'_b']),float(z[k+'_weak']),float(z[k+'_strong'])) for k in('own','free')}
def name_risk(h):
    w,b,weak,strong=_names()['free' if free_host(h) else 'own']; f=feats(h); return float(w[f].sum()/len(f)**.5+b),weak,strong
def site_name(h):
    """Brand imitation and name patterns together. Returns (strength or None, sentence, details)."""
    s,b,why=lookalike(h); r=reg(h); known=r in BRANDS.values() or r in OWNED; v,weak,strong=(0,1,1) if known else name_risk(h); level='strong' if s>=3 or v>=strong else 'weak' if s>=2 or v>=weak else None
    if s==2 and v>=weak: level='strong'
    t=[f'{why}.'] if s>=1 else []
    if v>=weak and not known: t.append('The name follows patterns common in past phishing sites.' if v<strong else 'The name strongly follows patterns common in past phishing sites.')
    return level,' '.join(t) or 'The name does not imitate a listed brand or look like past phishing names.',dict(imitates=b,name_score=round(v,2),weak_from=round(weak,2),strong_from=round(strong,2))
