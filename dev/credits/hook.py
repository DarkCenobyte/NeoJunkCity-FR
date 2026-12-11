"""Append display hooks to the FR build, preserving all existing CLR tokens.
Table sizes and offsets for this build were read by Tables.cs (System.Reflection.Metadata).
"""
import sys,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'runtime'))
from compact import Image,rd,wr,pad,align,struct
src=Image(P/'base.dll')
assert hashlib.sha256(src.b).hexdigest()=='894d834948b1e89037b2d13c8f9dd1129a3837d61c6b7514a2106e4ae8f06449'
b,m,p=src.b.copy(),src.meta,src.p
u=lambda x:struct.pack('<I',x)
meta=bytearray(b[m:m+rd(b,src.cli+12)])
assert not any(b[m+len(meta):])
streams={k:meta[rd(meta,i):rd(meta,i)+rd(meta,i+4)] for k,i in src.streams.items()}
tables=streams['#~'];ss=streams['#Strings'];bl=streams['#Blob']
def add(buf,data):
 off=len(buf);buf.extend(data);return off
def name(s):return add(ss,s.encode()+bytes(1))
# static void Frame(object,int32,object,float32,float32)
members=bytearray()
def method(n,args):
 sig=add(bl,bytes([len(args),*args]))
 token=0x0a000000+8636+len(members)//12
 members.extend(struct.pack('<III',907*8+1,name(n),sig))
 return bytes([40])+u(token)
frame=method('Frame',[0,5,1,28,8,28,12,12])
label=method('Label',[0,3,14,14,8,8])
speech=method('Speech',[0,3,14,14,8,8])
chat=method('Chat',[0,2,14,14,8])
word=method('Word',[0,2,14,14,8])
refresh=method('Refresh',[0,1,1,8])
artwork=method('Artwork',[0,2,1,28,8])
victory=method('Victory',[0,2,1,28,8])
narration=method('Narration',[0,3,1,28,8,14])
spacing=method('NarrationSpacing',[0,3,12,12,28,8])
language=bytes([40])+u(100686865)
rows=[
 (1,260,906,struct.pack('<HII',41*4+2,name('FrenchCredits'),name('NJC'))),
 (10,1221594,8635,members),
 (35,1796368,40,struct.pack('<4H5I',1,0,0,0,0,0,name('NJCFrenchCredits'),0,0))]
last=src.sections[-1]
def rva(pos):return pos-rd(b,last+20)+rd(b,last+12)
body,h,eh=src.body(1072)
assert h==12 and not eh and body[12:18]==bytes.fromhex('027b6a030004')
code=b'\x02\x28'+u(100686865)+b''.join(b'\x02\x7b'+u(t) for t in (67109738,67109739,67109740))+b'\x28'+u(0x0a000000+8636)
wr(body,4,rd(body,4)+len(code));wr(body,2,8,'H')
del b[m:];pad(b,4)
wr(tables,src.row(1072)-m-108,rva(len(b)))
b.extend(body[:12]+code+body[12:]);pad(b,4)
def inject(rid,at,extra,branches=()):
 body,h,eh=src.body(rid)
 assert h==12
 for offset,size in branches:
  fmt='b' if size==1 else 'i'
  delta=struct.unpack_from('<'+fmt,body,h+offset)[0]
  assert offset+size<=at<=offset+size+delta
  struct.pack_into('<'+fmt,body,h+offset,delta+len(extra))
 if eh:
  # LateUpdate uses small finally clauses. Shift both protected blocks and handlers.
  assert rid==20945 and at==0 and len(extra)%4==0 and len(eh)==3
  for end in eh:
   assert body[end-8:end-6]==bytes([2,0])
   for offset in (end-6,end-3):
    wr(body,offset,rd(body,offset,'H')+len(extra),'H')
 wr(body,4,rd(body,4)+len(extra));wr(body,2,max(8,rd(body,2,'H')),'H')
 wr(tables,src.row(rid)-m-108,rva(len(b)))
 b.extend(body[:h+at]+extra+body[h+at:]);pad(b,4)
# Insert just after loading the original label or dialogue, before the native lookup.
# JuiceText.NarratorFontFor has just fetched the original runtime font.
# Pass a duplicate, the language local and the source string, keeping the
# original reference on the stack for the normal coverage and fallback checks.
body,h,eh=src.body(8743)
assert h==12 and not eh and body[h+0x48]==0x6f and body[h+0x4d]==0x0b
inject(8743,0x4d,bytes([0x25,0x06,0x02])+narration)
# OutlineLineSpacing ends with Mathf.Max followed by its sole return.
# Pass the computed value, font and language. The hook returns a float.
body,h,eh=src.body(3127)
assert h==12 and not eh and body[h+0x7b]==0x28 and body[h+0x80]==0x2a
inject(3127,0x80,bytes([0x03])+language+spacing)
inject(1141,0x29,bytes.fromhex('027ba003000406')+label)
inject(18861,6,bytes.fromhex('027b36440004')+language+speech)
inject(2786,0x16,language+chat)
inject(20945,0,language+refresh+bytes(2))
inject(11804,0x39,language+word,[(0x29,4)])
inject(11827,0x63,language+word,[(0x50,1)])
inject(11828,0x30,language+word,[(0x1b,1),(0x23,1)])
inject(11833,0x0e,language+word,[(7,1)])
# 1.b selectors and the two instantiation paths. No branch crosses these insertions.
assert src.body(2259)[0][12:14]==bytes.fromhex('0316')
assert src.body(6550)[0][12+0x108]==0x2a
assert src.body(18245)[0][12+0x2b3]==0x0c
inject(2259,0,bytes([2,3])+artwork)
inject(6550,0x108,bytes([0x25])+language+victory)
inject(18245,0x2b4,bytes([8])+language+victory)

# FailState_SO has fields only for languages 0..8. The controller reads the
# getter both before translation and when refreshing an already open panel.
# Read the requested French line directly, even on paths without a setter.
# The 54 assets in 1.b have valid EnglishLineID values (52 distinct lines).
# Leave all serialized fields alone. If the manager, line or translation is
# unavailable, the original getter provides its normal English fallback.
def fail_text():
 tail=bytearray()
 def branch(op,target):
  return bytes([op])+struct.pack('b',len(tail)-target)
 # Build backwards. A failed null check leaves its duplicate to discard.
 tail[:0]=b'\x26'                         # pop, then native getter
 discard=len(tail)
 tail[:0]=b'\x2a'                         # ret translated text
 tail[:0]=branch(0x2d,discard)            # brtrue.s if null or empty
 tail[:0]=b'\x25\x28'+u(0x0a00014d)       # dup, String.IsNullOrEmpty
 tail[:0]=b'\x14\x03\x6f'+u(0x06005ef2)  # line.GetTranslation(null, language)
 tail[:0]=branch(0x2c,discard)
 tail[:0]=b'\x25'                         # dup line
 tail[:0]=b'\x02\x7b'+u(0x04000713)+b'\x6f'+u(0x06005643) # GetLine(EnglishLineID)
 tail[:0]=branch(0x2c,discard)
 tail[:0]=b'\x25\x28'+u(0x0a00014f)       # Unity object is alive
 tail[:0]=b'\x28'+u(0x06005130)           # KickStarter.speechManager
 tail[:0]=branch(0x33,0)                  # bne.un.s native getter
 return bytes([3,31,9])+tail
body,h,eh=src.body(0x7c2)
assert h==12 and not eh and body[h:h+4]==bytes.fromhex('03175945')
inject(0x7c2,0,fail_text())
valid=rd(tables,8,'Q')
for table,offset,count,row in reversed(rows):
 pos=24+4*(valid&((1<<table)-1)).bit_count()
 assert rd(tables,pos)==count
 wr(tables,pos,count+(len(row)//12 if table==10 else 1))
 end=offset-108+count*(12 if table==10 else len(row))
 tables[end:end]=row
meta=meta[:108]
for key,i in src.streams.items():
 data=streams[key];pad(data,4);wr(meta,i,len(meta));wr(meta,i+4,len(data));meta.extend(data)
wr(b,src.cli+8,rva(len(b)));wr(b,src.cli+12,len(meta));b.extend(meta)
wr(b,last+8,len(b)-rd(b,last+20))
wr(b,p+24+56,align(rva(len(b)),rd(b,p+24+32)));pad(b,rd(b,p+24+36))
size=len(b)-rd(b,last+20)
wr(b,p+24+8,rd(b,p+24+8)+size-rd(b,last+16));wr(b,last+16,size)
out=P.parent/'runtime/out/Managed/Assembly-CSharp.dll'
out.write_bytes(b)
assert Image(out).body(1072)[0][12:12+len(code)]==code
print(out,len(b))

