from pathlib import Path
import struct,collections,re,sys
D=Path(__file__).resolve().parents[2]/'Neo Junk City_Data'
def obj(b):
 off=struct.unpack_from('>Q',b,32)[0]
 i=b.index(b'\0',48)+6
 assert b[i-1]==0
 n,=struct.unpack_from('<i',b,i);i+=4
 ts=[]
 for _ in range(n):
  c,=struct.unpack_from('<i',b,i);ts.append(c);i+=23+16*(c==114)
 n,=struct.unpack_from('<i',b,i);i+=4;i=(i+3)&~3
 for _ in range(n):
  id,o,l,t=struct.unpack_from('<qqIi',b,i)
  yield id,ts[t],off+o,l,i
  i+=24
def string(b,i=0):
 n,=struct.unpack_from('<I',b,i)
 assert n<=len(b)-i-4
 return b[i+4:i+4+n].decode(),i+4+((n+3)&~3)
