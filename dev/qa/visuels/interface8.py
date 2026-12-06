"""Recompose les bandeaux avec les glyphes natifs, à la taille du jeu."""
from pixels import *
dest=here/'fr';dest.mkdir(exist_ok=True)
sizes={k:v[1:] for k,v in catalogue().items()}
def key(a,i):return f'sharedassets{a}.assets-{i}'
def read(k):
 w,h=sizes[k];b=(here/'src'/(k+'.rgba')).read_bytes()
 return [[b[j:j+4] for j in range(y*w*4,(y+1)*w*4,4)] for y in range(h)]
manifest=[]
def save(k,label,g,boxes):
 w,h=sizes[k];b=b''.join(b''.join(row) for row in g)
 (dest/(k+'.rgba')).write_bytes(b)
 (dest/(k+'.png')).write_bytes(png(w,h,b))
 manifest.append(dict(file=k,fr=label,boxes=boxes))
ink=bytes.fromhex('040e4eff');blank=ink[:3]+b'\0'
abc={}
def take(a,i,letters,xs,y):
 g=read(key(a,i))
 for ch,x in zip(letters,xs):
  w={'I':5,'!':3}.get(ch,7)
  abc[ch]=[[p if p[3] and p[0]>100 else None for p in row[x:x+w]] for row in g[y:y+7]]
take(10,427,'CHOSER!',[23,31,39,55,63,104,130],4)
take(7,312,'TPID',[2,37,45,51],3)
take(34,11,'LA',[30,51],3)
take(72,44,'KN',[32,72],3)
def label(g,text,center,y):
 pts={};x=0
 for ch in text:
  if ch==' ':x+=5;continue
  for j,row in enumerate(abc[ch]):
   for i,p in enumerate(row):
    if p:pts[x+i,y+j]=p
  x+=len(abc[ch][0])+1
 dx=round(center-(x-1)/2)
 for i,j in pts:
  for u in (-1,0,1):
   for v in (-1,0,1):g[j+v][dx+i+u]=ink
 for (i,j),p in pts.items():g[j][dx+i]=p
 return dx-1,dx+x
for a,i,n,start in [(7,312,'SPIDER',28),(34,11,'LIZARD',29),(35,11,'BAT',28),(44,2,'HYENA',29),(52,4,'SIDEWINDER',29),(60,30,'SHRIMP',29),(72,44,'LE KRAKEN',31),(72,22,'DR HYDNELLUM',0)]:
 k=key(a,i);w,h=sizes[k];src=read(k);g=[row[:] for row in src]
 for row in g[2:11]:row[:]=[blank]*w
 if n=='LE KRAKEN':label(g,n,w/2,3)
 else:
  # Centrer le mot entier. Les dernières lettres (T, P…) n'ont pas
  # la même largeur à chaque hauteur, mais le décalage doit rester fixe.
  block=[row[start:] if n!='DR HYDNELLUM' else row[2:18]+[blank]*4+row[24:97]
         for row in src[2:11]]
  width=1+max(i for row in block for i,p in enumerate(row) if p[3])
  x=(w-width)//2
  for y,line in enumerate(block,2):
   g[y][x:x+width]=line[:width]
 save(k,n,g,[[0,2,w,11]])
k=key(10,427);g=read(k)
for row in g[3:12]:row[:]=[blank]*278
# Two copies scroll as a single strip. Keep the original pitch of 133 pixels.
x,end=label(g,'CHOISIS TA PISTE !',78,4)
u,last=label(g,'CHOISIS TA PISTE !',211,4)
assert end<u and u-x==133
save(k,'CHOISIS TA PISTE !',g,[[x,3,max(end,134),12],[min(u,155),3,last,12]])
(here/'interface8.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=1),encoding='utf8')
