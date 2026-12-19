"""Append display hooks to the FR build, preserving all existing CLR tokens.
Table sizes and offsets for this build were read by Tables.cs (System.Reflection.Metadata).
"""
import sys,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'runtime'))
from compact import Image,rd,wr,pad,align,struct
src=Image(P/'base.dll')
assert hashlib.sha256(src.b).hexdigest()=='04120ec93b9ac79a7a93d27a6c981e0ab9723ed2ded1ad613b04a9603718ac14'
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
 token=0x0a000000+8912+len(members)//12
 members.extend(struct.pack('<III',914*8+1,name(n),sig))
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
retry_panel=method('RetryPanel',[0,3,1,28,2,8])
retry_line=method('RetryLine',[0,2,14,14,8])
notification=method('Notification',[0,3,14,14,8,8])
language=bytes([40])+u(100687343)
rows=[
 (1,260,913,struct.pack('<HII',42*4+2,name('FrenchCredits'),name('NJC'))),
 (10,1252816,8911,members),
 (35,1844588,41,struct.pack('<4H5I',1,0,0,0,0,0,name('NJCFrenchCredits'),0,0))]
last=src.sections[-1]
def rva(pos):return pos-rd(b,last+20)+rd(b,last+12)
body,h,eh=src.body(1085)
assert h==12 and not eh and body[12:18]==bytes.fromhex('027b82030004')
code=b'\x02\x28'+u(100687343)+b''.join(b'\x02\x7b'+u(t) for t in (67109762,67109763,67109764))+b'\x28'+u(0x0a000000+8912)
wr(body,4,rd(body,4)+len(code));wr(body,2,8,'H')
del b[m:];pad(b,4)
wr(tables,src.row(1085)-m-108,rva(len(b)))
b.extend(body[:12]+code+body[12:]);pad(b,4)
def inject(rid,at,extra,branches=()):
 body,h,eh=src.body(rid)
 assert h==12
 for offset,size in branches:
  fmt='b' if size==1 else 'i'
  delta=struct.unpack_from('<'+fmt,body,h+offset)[0]
  assert offset+size<=at<=offset+size+delta
  struct.pack_into('<'+fmt,body,h+offset,delta+len(extra))
 if eh and rid==4118:
  assert at==0x1c0 and len(extra)==12 and len(eh)==2
 elif eh:
  # LateUpdate uses small finally clauses. Shift both protected blocks and handlers.
  assert rid==21423 and at==0 and len(extra)%4==0 and len(eh)==3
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
body,h,eh=src.body(9164)
assert h==12 and not eh and body[h+0x48]==0x6f and body[h+0x4d]==0x0b
inject(9164,0x4d,bytes([0x25,0x06,0x02])+narration)
# OutlineLineSpacing ends with Mathf.Max followed by its sole return.
# Pass the computed value, font and language. The hook returns a float.
body,h,eh=src.body(3158)
assert h==12 and not eh and body[h+0x7b]==0x28 and body[h+0x80]==0x2a
inject(3158,0x80,bytes([0x03])+language+spacing)
inject(1154,0x29,bytes.fromhex('027bb803000406')+label)
inject(19339,6,bytes.fromhex('027b52470004')+language+speech)
# ActionNarratorMessage and ActionSystemMessage share a fallback when
# MessageTextID is absent. Translate at the source, before display and
# logging. The branch at 0x3d must still skip this path for a valid ID.
for rid,field in ((18189,0x04004262),(18303,0x040042b0)):
 body,h,eh=src.body(rid)
 assert h==12 and not eh
 assert body[h+0x3d:h+0x46]==bytes.fromhex('2d07027b')+u(field-1)+b'\x2a'
 assert body[h:h+6]==language+b'\x0a'
 inject(rid,0x45,b'\x02\x7b'+u(field)+b'\x06'+notification,[(0x3e,1)])
inject(2813,0x16,language+chat)
inject(21423,0,language+refresh+bytes(2))
inject(12271,0x39,language+word,[(0x29,4)])
inject(12294,0x63,language+word,[(0x50,1)])
inject(12295,0x30,language+word,[(0x1b,1),(0x23,1)])
inject(12300,0x0e,language+word,[(7,1)])
# 1.C selectors and the two instantiation paths. No branch crosses these insertions.
assert src.body(2286)[0][12:14]==bytes.fromhex('0316')
assert src.body(6968)[0][12+0x120]==0x2a
assert src.body(18723)[0][12+0x2b3]==0x0c
inject(2286,0,bytes([2,3])+artwork)
inject(6968,0x120,bytes([0x25])+language+victory)
inject(18723,0x2b4,bytes([8])+language+victory)

# FailState_SO has fields only for languages 0..8. The controller reads the
# getter both before translation and when refreshing an already open panel.
# Read the requested French line directly, even on paths without a setter.
# The 54 assets in 1.C have valid EnglishLineID values (52 distinct lines).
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
 tail[:0]=b'\x25\x28'+u(0x0a000156)       # dup, String.IsNullOrEmpty
 tail[:0]=b'\x14\x03\x6f'+u(0x060060d1)  # line.GetTranslation(null, language)
 tail[:0]=branch(0x2c,discard)
 tail[:0]=b'\x25'                         # dup line
 tail[:0]=b'\x02\x7b'+u(0x0400072f)+b'\x6f'+u(0x06005821) # GetLine(EnglishLineID)
 tail[:0]=branch(0x2c,discard)
 tail[:0]=b'\x25\x28'+u(0x0a000158)       # Unity object is alive
 tail[:0]=b'\x28'+u(0x0600530e)           # KickStarter.speechManager
 tail[:0]=branch(0x33,0)                  # bne.un.s native getter
 return bytes([3,31,10])+tail
body,h,eh=src.body(0x000007dd)
assert h==12 and not eh and body[h:h+4]==bytes.fromhex('03175945')
inject(0x000007dd,0,fail_text())
# PauseMenuFx.ShowQuestion has completed both finally blocks by the time
# the buttons have been toggled. Insert before ReplayIntro, after SetActive.
body,h,eh=src.body(4118)
assert h==12 and body[h+0x1c0:h+0x1c6]==bytes.fromhex('02287d060006')
assert body[504:]==bytes.fromhex('011c00000200610059ba000e00000000020030012858010e00000000')
inject(4118,0x1c0,bytes([2,3])+language+retry_panel)
# Reflow the trim result only in PauseMenuFx.Text, including language changes.
body,h,eh=src.body(4120)
assert h==12 and not eh and body[h+0x86:]==bytes.fromhex('6f1d01000a2a')
inject(4120,0x8b,language+retry_line)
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
assert Image(out).body(1085)[0][12:12+len(code)]==code
print(out,len(b))

