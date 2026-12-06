"""Reconstruit l’en-tête du couplet 4 sur la grille native."""
from pixels import *
W,H=242,271
def raw(n):return (here/'src'/('sharedassets40.assets-'+str(n)+'.rgba')).read_bytes()
def zoom(w,h,b,k,bg=None):
 out=bytearray()
 for y in range(h):
  line=bytearray()
  for x in range(w):
   j=4*(y*w+x);pix=b[j:j+4]
   if bg and not pix[3]:pix=bytes(bg)+b'\xff'
   line.extend(pix*k)
  out.extend(line*k)
 return png(w*k,h*k,out)
def grid(b):return [[b[i:i+4] for i in range(y*W*4,(y+1)*W*4,4)] for y in range(len(b)//(4*W))]
def pack(g):return b''.join(b''.join(row) for row in g)
def col(h):return bytes.fromhex(h+'ff')
clear=bytes(4);black=col('000000');white=col('ffffff')
pal={col(h) for h in '9cbab5 fcffe7 ffffff c7eada eef8f6 3c6961 afc5bc a0bdb5'.split()}
en=grid(raw(185));out=[row[:] for row in en]
others=[grid(raw(n)) for n in (104,158,213,41,57,169)]
# Recover art hidden under the English header from the other official versions.
for y in range(27,52):
 for x in range(42,201):
  samples=[g[y][x] for g in [en]+others]
  art=[c for c in samples if c[3] and c not in (black,white,col('fffcff'))]
  out[y][x]=collections.Counter(art).most_common(1)[0][0] if art else clear
# Same 5 × 7 alphabet and 3-pixel strokes as the international title cards.
abc={'C':[15,16,16,16,16,16,15],'O':[14,17,17,17,17,17,14],
'U':[17,17,17,17,17,17,14],'P':[30,17,17,30,16,16,16],
'L':[16,16,16,16,16,16,31],'E':[31,16,16,30,16,16,31],
'T':[31,4,4,4,4,4,4],'4':[17,17,17,31,1,1,1]}
points=[(start+3*j+u,28+3*i+v) for ch,start in zip('COUPLET4',[44,62,80,98,116,134,152,182]) for i,m in enumerate(abc[ch]) for j in range(5) if m&(16>>j) for u in range(3) for v in range(3)]
for x,y in points:
 for dx,dy in [(0,1),(-1,1),(-1,2),(0,2)]:out[y+dy][x+dx]=black
for x,y in points:out[y][x]=white
