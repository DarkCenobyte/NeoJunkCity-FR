"""Extrait uniquement les textures utiles aux tracés de la version Steam 1.C."""
from pathlib import Path
import collections, json, os, struct, sys, zlib, binascii

base=Path(__file__).resolve().parent
dev=base.parents[1]
here=base/'_travail'
sys.path.insert(0,str(dev))
from unity import obj,string

D=Path(os.environ.get('NJC_ART_SOURCE',dev.parents[1]/'Neo Junk City_Data'))
# Identifiants Unity des 28 textures et des variantes utilisées pour retrouver
# les pixels du décor derrière les lettres. L'ordre des variantes est important
# en cas d'égalité dans le choix de la couleur la plus fréquente.
SIGN_VARIANTS=(69,121,124,90,169,146,57,35)
IDS={
 2:(29,64,177,195,344,483,594),4:(145,),5:(42,),7:(312,),10:(284,427),
 14:(7,),20:(217,136,179,199,16,181),27:(14,),
 30:(75,157,122,152,96,66,158,179,*SIGN_VARIANTS),
 34:(11,),35:(11,),40:(185,104,158,213,41,57,169),44:(2,),48:(163,191,341),
 52:(4,),60:(30,),72:(22,44)
}

# Les coordonnées de lettrage utilisent les clés de travail historiques.
# La 1.C a déplacé les textures. Les homonymes des lettres ont été distingués
# par leurs pixels d'origine, pas seulement par leur nom.
STEAM_1C={
 2:(31, 66, 179, 197, 351, 494, 606),
 4:(147,),
 5:(42,),
 7:(313,),
 10:(287, 431),
 14:(7,),
 20:(219, 137, 180, 201, 16, 182),
 27:(14,),
 30:(77, 160, 124, 155, 98, 67, 161, 183, 70, 123, 126, 92, 172, 149, 58, 35),
 34:(12,),
 35:(13,),
 40:(186, 105, 159, 214, 42, 58, 170),
 44:(2,),
 48:(168, 196, 351),
 52:(4,),
 60:(33,),
 72:(23, 46),
}
def objects(name):
 level=int(name[len('sharedassets'):-len('.assets')])
 wanted=dict(zip(STEAM_1C[level],IDS[level],strict=True))
 assert len(wanted)==len(IDS[level])
 with (D/name).open('rb') as f:
  start=f.read(48)
  header=start+f.read(struct.unpack_from('>Q',start,32)[0]-48)
  for i,c,pos,n,_ in obj(header):
   if i not in wanted:continue
   assert c==28,(name,i,c)
   key=wanted.pop(i)
   f.seek(pos)
   yield key,c,f.read(n)
 assert not wanted,(name,wanted)

def catalogue():
 return json.loads((here/'textures.json').read_text(encoding='utf8'))

def png(w,h,raw):
 assert len(raw)==4*w*h
 def chunk(k,b):return struct.pack('>I',len(b))+k+b+struct.pack('>I',binascii.crc32(k+b))
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+raw[j:j+w*4] for j in range(0,len(raw),w*4)),9))+chunk(b'IEND',b'')

def texture(v):
 name,q=string(v)
 w,h,_,_,fmt,mip=struct.unpack_from('<6i',v,q+8)
 assert fmt in (3,4) and mip==1 and not struct.unpack_from('<I',v,q+84)[0],name
 off,n=struct.unpack_from('<QI',v,q+88)
 file=string(v,q+100)[0]
 assert Path(file).name==file and file.endswith('.resS')
 with (D/file).open('rb') as f:
  f.seek(off)
  raw=f.read(n)
 assert len(raw)==w*h*fmt
 if fmt==3:raw=b''.join(raw[i:i+3]+bytes([255]) for i in range(0,len(raw),3))
 return w,h,b''.join(raw[j:j+4*w] for j in reversed(range(0,4*w*h,4*w)))

def export():
 dest=here/'src'
 dest.mkdir(parents=True,exist_ok=True)
 table={}
 for a in IDS:
  f=f'sharedassets{a}.assets'
  for i,_,v in objects(f):
   key=f'{f}-{i}'
   w,h,data=texture(v)
   (dest/(key+'.rgba')).write_bytes(data)
   (dest/(key+'.png')).write_bytes(png(w,h,data))
   table[key]=[string(v)[0],w,h]
 (here/'textures.json').write_text(json.dumps(table,ensure_ascii=False),encoding='utf8')

if __name__=='__main__':export()
