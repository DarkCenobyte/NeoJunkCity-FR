from unity import *
import json
P=Path(__file__).resolve().parent
def int4(v,i):return struct.unpack_from('<i',v,i)[0]
def read(v):
 i=260
 for j in range(int4(v,256)):
  start=i
  try:
   typ,id=struct.unpack_from('<ii',v,i);i+=8
   scene,i=string(v,i);who,i=string(v,i);en_at=i;en,i=string(v,i);ctx,i=string(v,i)
   kind,n=struct.unpack_from('<ii',v,i);i+=8
   assert 0<=n<=10,(kind,n)
   count=i-4
   langs=[]
   for _ in range(n):s,i=string(v,i);langs.append(s)
   yield dict(j=j,id=id,typ=typ,scene=scene,who=who,en=en,ctx=ctx,kind=kind,langs=langs,count=count,end=i,start=start,en_at=en_at)
   i+=52
  except:
   print(j,start,i,v[start:start+160]);raise
