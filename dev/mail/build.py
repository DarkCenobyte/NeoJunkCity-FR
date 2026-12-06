from pathlib import Path
import json,re,sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
from unity import D,obj,string
def fmt(s):
    # U+00A0 is present in the game's fallback font. Never modify technical keys.
    s=re.sub(r' (?=[:!?%»])','\xa0',s).replace('« ','«\xa0')
    return re.sub(r'(?<=\d) (?=\d{3}\b)','\xa0',s)
def mail():
    src=(D/'StreamingAssets'/'EmailData.txt').read_text(encoding='utf8')
    dst=P/'EmailData_FR.txt'
    fr=dst.read_text(encoding='utf8').splitlines()
    assert len(src.splitlines())==len(fr)
    out=[]
    for a,b in zip(src.splitlines(),fr):
        if not a:
            assert not b
            out.append('')
            continue
        key,title,body=b.split(':',2)
        assert key==a.split(':')[0] and title and body and body.endswith('<end>')
        assert re.findall(r'<br>|<end>|<3|####|deaddrop\.\S+',a)==re.findall(r'<br>|<end>|<3|####|deaddrop\.\S+',b),(key,a,b)
        out.append(':'.join((key,fmt(title),fmt(body))))
    dst.write_bytes('\r\n'.join(out).encode('utf8'))
    print('mail',len([k for k in out if k]),dst.stat().st_size)
def journal():
    b=(D/'resources.assets').read_bytes()
    official={i:json.loads(string(b,string(b,o)[1])[0])['entries'] for i,c,o,l,_ in obj(b) if i in (1696,1699)}
    en={v['key']:v for v in official[1696]}
    lines=(P/'journal.fr').read_text(encoding='utf8').splitlines()
    assert len(lines)==len(official[1699])
    out=[]
    for a,line in zip(official[1699],lines):
        k,n,d=line.split('|')
        assert k==a['key'] and n and bool(d)==bool(a['description'])
        d=d.replace('\\n','\n')
        assert re.findall(r'\{\d+\}',n+d)==re.findall(r'\{\d+\}',a['name']+a['description'])
        if k in en:assert re.findall(r'\n+',d)==re.findall(r'\n+',en[k]['description']),k
        d=re.sub(r'"([^"\n]+)"',r'« \1 »',d)
        out.append(dict(key=k,name=fmt(n),description=fmt(d)))
    dest=P/'French.json'
    dest.write_bytes((json.dumps(dict(entries=out),ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    assert json.loads(dest.read_text(encoding='utf8'))['entries']==out
    print('journal',len(out),dest.stat().st_size)
if __name__=='__main__':
    mail()
    journal()
