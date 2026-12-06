"""Vérifie les zones de texte et produit les seuls deltas de pixels intégrés au module."""
from pixels import *
import hashlib
dest=here/'fr'
keys={k:v[0] for k,v in catalogue().items()}
def u(x):return struct.pack('<I',x)
def s(x):
 b=x.encode();assert len(b)<128
 return bytes([len(b)])+b
def sha(b):return hashlib.sha256(b).hexdigest()
def flip(b,w,h):return b''.join(b[y*4*w:(y+1)*4*w] for y in reversed(range(h)))
def main():
 entries=[]
 for name in ['interface8','enseignes','chapitres','militaire']:
  p=here/(name+'.json')
  entries.extend(json.loads(p.read_text(encoding='utf8')))
 index={a['file']:a for a in entries};assert len(index)==len(entries)
 output={};report=[]
 for f in sorted({k.split('-')[0] for k in keys}):
  for i,c,v in objects(f):
   k=f+'-'+str(i)
   if k not in index:continue
   a=index[k];name=keys[k];assert name not in output
   n,q=string(v);w,h,original=texture(v)
   fmt,mips=struct.unpack_from('<ii',v,q+24);assert fmt in (3,4) and mips==1
   offset,size=struct.unpack_from('<QI',v,q+88);file=string(v,q+100)[0]
   with (D/file).open('rb') as fh:fh.seek(offset);raw=fh.read(size)
   assert len(raw)==w*h*fmt
   b=(dest/(k+'.rgba')).read_bytes();assert len(b)==len(original)
   assert all(0<=x<X<=w and 0<=y<Y<=h for x,y,X,Y in a['boxes']),(k,a['boxes'],w,h)
   # Preserve invisible RGB bytes too, including those outside the lettering.
   new=bytearray(original);changed=[]
   for j in range(0,len(b),4):
    if b[j:j+4]==original[j:j+4] or b[j+3]==original[j+3]==0:continue
    x=(j//4)%w;y=j//(4*w)
    assert any(l<=x<rr and top<=y<bot for l,top,rr,bot in a['boxes']),(k,x,y)
    new[j:j+4]=b[j:j+4];changed.append((h-1-y)*w+x)
   assert changed,k
   (dest/(k+'.final')).write_bytes(new)
   (dest/(k+'.png')).write_bytes(png(w,h,bytes(new)))
   bottom=flip(new,w,h);base=bytearray(flip(original,w,h))
   runs=bytearray();ids=sorted(changed);lo=last=ids[0]
   for j in ids[1:]+[w*h+1]:
    if j!=last+1:
     data=bottom[4*lo:4*(last+1)]
     runs+=u(lo)+u(last-lo+1)+data
     base[4*lo:4*(last+1)]=data
     lo=j
    last=j
   assert base==bottom
   signature='-'.join('%02X'%v for v in hashlib.sha256(raw).digest())
   output[name]=s(name)+s(file)+s(signature)+struct.pack('<QIII',offset,w,h,fmt)+u(len(runs))+runs
   report.append(dict(a,name=name,w=w,h=h,pixels=len(changed),sha=sha(bottom)))
 assert len(output)==len(index)==28,(len(output),len(index))
 blob=u(1)+u(len(output))+b''.join(output[k] for k in sorted(output))
 (dev/'credits').mkdir(exist_ok=True)
 (dev/'credits/Pixels.bin').write_bytes(blob)
 (here/'controle.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf8')
 print(len(output),'images,',sum(a['pixels'] for a in report),'pixels,',len(blob),'octets')
if __name__=='__main__':main()
