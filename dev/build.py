"""Construction des deltas pour la version Steam Windows 1.C."""
from speech import D, P, obj, read, string, int4, json, struct, re
from pathlib import Path
import gzip, hashlib, unicodedata

import difflib
import narrator85
import neon819
def original(path):
 backup=D.parent/'NJC-FR-originaux'/Path(path).name
 return (backup if backup.is_file() else D/path).read_bytes()
digest=lambda b:hashlib.sha256(b).hexdigest()
u=lambda i:struct.pack('<I',i)
def string4(s):
 b=s.encode()
 return u(len(b))+b+bytes(-len(b)%4)
def typography(s):
 s=unicodedata.normalize('NFC',s).replace('\u202f','\xa0').replace('’',"'").replace('…','...').replace('“','"').replace('”','"')
 s=re.sub(r'(?<=\S)[ \xa0]+(?=[!?:;%»])|(?<=«)[ \xa0]+','\xa0',s)
 return s
def tags(s):return re.findall(r'<[^<>]{1,75}>|\{[^{}]{1,50}\}|\[(?:(?:input|var|localvar|expression|wait|continue|param):[^\]]+|button)\]',s,re.I)
class Translation(bytes):
 # Literal French, with references back to the local unmodified line for
 # passthrough entries, lyrics, tags and other long unchanged fragments.
 def pieces(self):
  if self.same:
   return [(self.at,len(self))]
  parts=[];cursor=0
  for i,j,n in difflib.SequenceMatcher(None,self.en,self[4:4+self.length],autojunk=False).get_matching_blocks():
   if n<9:continue
   if cursor<j+4:parts.append(bytes(self[cursor:j+4]))
   parts.append((self.at+4+i,n))
   cursor=j+4+n
  if cursor<len(self):parts.append(bytes(self[cursor:]))
  return parts
def resource_edits(b,fr,a):
 rows=list(obj(b));_,_,o,n,ix=next(r for r in rows if r[0]==14517)
 v=b[o:o+n];assert len(a)==13455 and len(fr)==len(a)
 changes=[]
 for x in a:
  p=x['count'];q=x['end']
  assert int4(v,p)==10 and x['langs'][8:]==['','']
  txt=fr[x['j']]
  tr=Translation(string4(txt));tr.at=o+x['en_at'];tr.en=x['en'].encode()
  tr.same=(x['en']==txt);tr.length=len(txt.encode())
  assert b[tr.at:tr.at+len(tr.en)+4]==u(len(tr.en))+tr.en
  changes.append((o+q-4,4,tr))
 p=a[-1]['end']+68
 assert int4(v,p)==11
 i=p+4
 for _ in range(10):_,i=string(v,i);i+=20
 label,j=string(v,i)
 assert label=='French' and int4(v,j+16)==1 and len(v)-j==52
 changes.append((o+i,j+20-i,string4('Français')+v[j:j+16]+u(0)))
 grow=sum(len(data)-old for _,old,data in changes)
 changes.append((ix+16,4,u(n+grow)))
 pad=(-n-grow)%8
 changes.append((o+n,(-n)%8,bytes(pad)))
 shift=grow+pad-(-n)%8
 # Each object contributes its growth, including padding, to all later objects.
 shifts=[(o,shift),narrator85.edits(b,rows,changes),neon819.edits(b,rows,changes)]
 for id,c,start,l,pos in rows:
  amount=sum(growth for offset,growth in shifts if offset<start)
  if amount:changes.append((pos+8,8,struct.pack('<q',struct.unpack_from('<q',b,pos+8)[0]+amount)))
 changes.append((24,8,struct.pack('>Q',len(b)+sum(growth for _,growth in shifts))))
 return sorted(changes)
def patch_edits(src,edits):
 pos=0
 for off,n,data in edits:
  assert off>=pos
  if off>pos:yield (pos,off-pos)
  if isinstance(data,Translation):yield from data.pieces()
  elif isinstance(data,narrator85.FontData):
   for part in match(src[off:off+n],data):
    yield (off+part[0],part[1]) if isinstance(part,tuple) else part
  elif data:yield data
  pos=off+n
 if pos<len(src):yield (pos,len(src)-pos)
def match(src,dst,k=24):
 # Match original blocks even when Unity or the Mono metadata writer moved them.
 index={}
 for i in range(0,len(src)-k+1,k):
  key=src[i:i+k]
  if key not in index:index[key]=i
 p=start=0
 while p+k<=len(dst):
  i=index.get(dst[p:p+k])
  if i is None:p+=1;continue
  while p>start and i and dst[p-1]==src[i-1]:p-=1;i-=1
  if p>start:yield dst[start:p]
  n=k;step=65536
  while step:
   while i+n+step<=len(src) and p+n+step<=len(dst) and src[i+n:i+n+step]==dst[p+n:p+n+step]:n+=step
   step//=2
  yield i,n
  p+=n;start=p
 if start<len(dst):yield dst[start:]
def delta(src,ops):
 buf=bytearray(b'NJC1');target=bytearray();literal=0
 source=memoryview(src)
 for op in ops:
  if isinstance(op,bytes):buf+=b'L'+u(len(op))+op;target+=op;literal+=len(op)
  else:
   i,n=op;buf+=b'C'+u(i)+u(n);target.extend(source[i:i+n])
 buf+=b'E'
 return gzip.compress(buf,compresslevel=9,mtime=0),bytes(target),literal
def check_resource(src,dst,fr,a):
 assert len(dst)==struct.unpack_from('>Q',dst,24)[0]
 old=list(obj(src));new=list(obj(dst));assert len(old)==len(new)
 fonts={narrator85.FONT_ID:narrator85.verify,neon819.FONT_ID:neon819.verify}
 for (id,c,o,n,_),(id2,c2,o2,n2,_) in zip(old,new):
  assert (id,c)==(id2,c2) and o2%8==0
  if id in fonts:fonts[id](src[o:o+n],dst[o2:o2+n2]);continue
  if id!=14517:assert src[o:o+n]==dst[o2:o2+n2];continue
  v=dst[o2:o2+n2];rows=list(read(v));assert len(rows)==len(a)
  for x,y in zip(a,rows):
   assert all(x[k]==y[k] for k in ('id','en','scene','who','ctx','typ','kind'))
   assert y['langs']==x['langs'][:-1]+[fr[x['j']]]
  i=rows[-1]['end']+68
  assert int4(v,i)==11;i+=4
  for _ in range(11):s,i=string(v,i);i+=20
  assert s=='Français' and v[i-4:i]==bytes(4) and len(v)-i==32
def package(fr,dest,a):
 dest.mkdir(exist_ok=True,parents=True)
 manifest=[]
 additions={'StreamingAssets/EmailData_FR.txt':P/'mail/EmailData_FR.txt',
            'StreamingAssets/French.json':P/'mail/French.json',
            'StreamingAssets/FrenchCredits.png':P/'art/FrenchCredits.png',
            'Managed/NJCFrenchCredits.dll':P/'runtime/out/Managed/NJCFrenchCredits.dll'}
 for path in ['resources.assets','level0','Managed/Assembly-CSharp.dll','sharedassets0.assets','resources.assets.resS',*additions]:
  new=path in additions
  src=b'' if new else original(path)
  if path=='resources.assets':
   patch,dst,n=delta(src,patch_edits(src,resource_edits(src,fr,a)))
   check_resource(src,dst,fr,a)
  elif path=="sharedassets0.assets":
   import font84
   patch,dst,n=delta(src,font84.operations(src,obj,patch_edits,match))
   font84.verify(src,dst,obj)
  elif path=='resources.assets.resS':
   patch,dst,n=delta(src,neon819.stream_ops(src))
   neon819.verify_stream(src,dst)
  else:
   target=additions.get(path,P/'runtime/out'/path).read_bytes()
   patch,dst,n=delta(src,match(src,target,k=8) if src else [target])
   assert dst==target
  print(path,'copied',len(dst)-n,'literal',n,'compressed',len(patch))
  name=Path(path).name+'.njc'
  (dest/name).write_bytes(patch)
  manifest.append(dict(path=path,delta=name,before=None if new else digest(src),after=digest(dst),size=len(dst)))
 (dest/'manifest.json').write_text(json.dumps(manifest,indent=1),encoding='ascii')
