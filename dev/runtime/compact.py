"""Preserve all original CLR tokens and every untouched method body.
Move metadata behind the last section's original relocation block, then append
only edited IL. Keep relocation data and all native RVAs intact. Version 1.b only.
"""
import struct,json,pathlib
P=pathlib.Path(__file__).resolve().parent
def rd(b,o,f='I'):return struct.unpack_from('<'+f,b,o)[0]
def wr(b,o,x,f='I'):struct.pack_into('<'+f,b,o,x)
def align(n,k):return (n+k-1)//k*k
def pad(b,k):b.extend(bytes(-len(b)%k))
class Image:
 def __init__(self,path):
  b=self.b=bytearray(path.read_bytes())
  p=self.p=rd(b,60)
  assert b[p:p+4]==b'PE\0\0' and rd(b,p+20,'H')==224
  self.sections=[p+248+40*i for i in range(rd(b,p+6,'H'))]
  self.cli=self.off(rd(b,p+120+14*8))
  self.meta=self.off(rd(b,self.cli+8))
  m=self.meta
  assert b[m:m+4]==b'BSJB'
  c=m+16+rd(b,m+12)
  self.streams={}
  count=rd(b,c+2,'H');c+=4
  for _ in range(count):
   e=b.index(0,c+8)
   name=b[c+8:e].decode()
   self.streams[name]=c-m
   c=align(e+1,4)
  c=m+rd(b,m+self.streams['#~'])
  valid=rd(b,c+8,'Q')
  flags=b[c+6]
  st,gu,bl=[4 if flags&f else 2 for f in (1,2,4)]
  c+=24
  counts={}
  for i in range(64):
   if valid>>i&1:counts[i]=rd(b,c);c+=4
  def sz(*idx,bits=0):return 4 if max(counts.get(i,0) for i in idx)>=(1<<(16-bits)) else 2
  sizes=[2+st+3*gu,sz(0,26,35,1,bits=2)+2*st,4+2*st+sz(2,1,27,bits=2)+sz(4)+sz(6),sz(4),2+st+bl,sz(6)]
  self.methods=c+sum(n*counts.get(i,0) for i,n in enumerate(sizes))
  self.stride=8+st+bl+sz(8)
 def off(self,rva):
  for s in self.sections:
   x=rva-rd(self.b,s+12)
   if 0<=x<rd(self.b,s+16):return x+rd(self.b,s+20)
  raise ValueError(rva)
 def row(self,rid):return self.methods+self.stride*(rid-1)
 def body(self,rid):
  b=self.b
  start=self.off(rd(b,self.row(rid)))
  if b[start]&3==2:return b[start:start+1+(b[start]>>2)],1,[]
  assert b[start]&3==3
  h=rd(b,start,'H')>>12<<2
  assert h==12
  end=start+h+rd(b,start+4)
  catches=[]
  if b[start]&8:
   x=align(end,4)
   assert b[x] in (1,65)
   fat=b[x]==65
   end=x+(rd(b,x)>>8 if fat else b[x+1])
   stride=24 if fat else 12
   catches=[j+stride-4-start for j in range(x+4,end,stride)]
  return b[start:end],h,catches
def vint(n):
 if n<128:return bytes([n])
 if n<16384:return (n|0x8000).to_bytes(2,'big')
 return (n|0xc0000000).to_bytes(4,'big')
def stringheap(old):
 d={};i=1
 while i<len(old):
  first=old[i]
  if not first:i+=1;continue
  n=1 if first<128 else 2 if first<192 else 4
  size=int.from_bytes(old[i:i+n],'big')&{1:127,2:16383,4:0x1fffffff}[n]
  value=old[i+n:i+n+size-1].decode('utf-16-le',errors='surrogatepass')
  d[value]=i;i+=n+size
 return d
def rebuild():
 import hashlib
 backup=P.parents[2]/'NJC-FR-originaux/Assembly-CSharp.dll'
 src=Image(backup if backup.is_file() else P.parents[2]/'Neo Junk City_Data/Managed/Assembly-CSharp.dll')
 if hashlib.sha256(src.b).hexdigest()!='39fd23a170d3ede8ab27e4cd1d81d1fb4e056ed80bb184787d3f2300a4f2dfa2':
  raise ValueError('DLL incompatible avec la version 1.b')
 edited=Image(P/'intermediate.dll')
 b,p,m=src.b,src.p,src.meta
 meta=bytearray(b[m:m+rd(b,src.cli+12)])
 assert b[src.sections[-1]:src.sections[-1]+6]==b'.reloc'
 assert not rd(b,p+120+4*8) and not rd(b,src.cli+36)
 last=src.sections[-1]
 assert rd(b,last+20)+rd(b,last+16)==len(b)
 def rva():return len(b)-rd(b,last+20)+rd(b,last+12)
 # Clear the obsolete metadata copy. Unrelated IL remains byte-identical.
 b[m:m+len(meta)]=bytes(len(meta))
 us=src.streams['#US'];start=rd(meta,us);end=start+rd(meta,us+4)
 strings=bytearray(meta[start:end]); offsets=stringheap(strings)
 def intern(value):
  if value not in offsets:
   offsets[value]=len(strings)
   special=any(ord(c)>126 or 1<=ord(c)<=8 or 14<=ord(c)<=31 or c in "'-" for c in value)
   raw=value.encode('utf-16-le',errors='surrogatepass')+bytes([special])
   strings.extend(vint(len(raw))+raw)
  assert offsets[value]<1<<24
  return 0x70000000|offsets[value]
 for item in json.loads((P/'plan.json').read_text()):
  body,h,eh=edited.body(item['newRid'])
  if h>1:wr(body,8,item['locals'])
  for x in item['refs']:
   assert x['token']&0xffffff
   wr(body,h+x['pos'],x['token'])
  for x in item['strings']:wr(body,h+x['pos'],intern(x['text']))
  for off,token in zip(eh,item['catches'],strict=True):
   if token:wr(body,off,token)
  pad(b,4)
  wr(meta,src.row(item['rid'])-m,rva())
  b.extend(body)
 pad(strings,4)
 delta=len(strings)-(end-start)
 for pos in src.streams.values():
  if rd(meta,pos)>=end:wr(meta,pos,rd(meta,pos)+delta)
 wr(meta,us+4,len(strings))
 meta[start:end]=strings
 pad(b,4)
 wr(b,src.cli+8,rva());wr(b,src.cli+12,len(meta))
 b.extend(meta)
 # Keep the base relocation directory at its old address, but retain the section in memory.
 b[last:last+8]=b'.njcfr\0\0'
 wr(b,last+36,0x40000040)
 wr(b,last+8,len(b)-rd(b,last+20))
 wr(b,p+24+56,align(rva(),rd(b,p+24+32)))
 pad(b,rd(b,p+24+36))
 extra=len(b)-rd(b,last+20)-rd(b,last+16)
 wr(b,last+16,len(b)-rd(b,last+20))
 wr(b,p+24+8,rd(b,p+24+8)+extra)
 wr(b,p+24+64,0)
 dest=P/'out/Managed/Assembly-CSharp.dll'
 dest.write_bytes(b)
 check=Image(dest)
 for item in json.loads((P/'plan.json').read_text()):check.body(item['rid'])
 print('New user strings:',delta,'bytes. Patched DLL:',len(b),'bytes.')
if __name__=='__main__':rebuild()

