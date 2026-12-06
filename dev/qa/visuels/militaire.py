"""Lettrage original du couplet 4 redessiné sur la grille native de 242 × 271."""
from chapitre4 import en,out,black,white,clear,col,pal,pack,W,H,here,png,zoom
import json
# Contours sur une grille de 30 × 28. Le premier tracé est plein, les suivants sont évidés.
shapes={
'M':[[(0,0),(9,0),(15,8),(21,0),(30,0),(28,3),(28,28),(20,28),(20,13),(15,20),(10,13),(10,28),(2,28),(2,3)]],
'A':[[(0,28),(10,0),(20,0),(30,28),(21,28),(19,22),(11,22),(9,28)],[(12,16),(15,6),(18,16)]],
'R':[[(0,0),(25,0),(30,5),(30,14),(24,18),(30,28),(21,28),(15,18),(10,18),(10,28),(2,28),(2,3)],[(10,7),(21,7),(21,12),(10,12)]],
'C':[[(5,0),(30,0),(30,7),(9,7),(9,21),(30,21),(30,28),(5,28),(0,23),(0,5)]],
'H':[[(0,0),(11,0),(11,10),(19,10),(19,0),(30,0),(28,3),(28,25),(30,28),(19,28),(19,17),(11,17),(11,28),(0,28),(2,25),(2,3)]],
'E':[[(0,0),(30,0),(30,7),(10,7),(10,10),(29,10),(26,17),(10,17),(10,21),(30,21),(30,28),(0,28),(2,25),(2,3)]],
'D':[[(0,0),(23,0),(30,7),(30,21),(23,28),(0,28),(2,25),(2,3)],[(11,7),(18,7),(21,10),(21,18),(18,21),(11,21)]],
'L':[[(0,0),(12,0),(12,21),(30,21),(30,28),(0,28),(2,25),(2,3)]],
'O':[[(6,0),(24,0),(30,6),(30,22),(24,28),(6,28),(0,22),(0,6)],[(10,7),(20,7),(20,21),(10,21)]],
'T':[[(0,0),(30,0),(30,9),(25,7),(20,7),(20,26),(23,28),(7,28),(10,26),(10,7),(5,7),(0,9)]]
}
def inside(x,y,poly):
 result=False
 for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
  if (y<b)!=(y<d) and x<a+(y-b)*(c-a)/(d-b):result=not result
 return result
cream,metal,light,edge,shade=map(col,['fcffe7','9cbab5','c7eada','eef8f6','3c6961'])
# Réutiliser l’en-tête du couplet 4 en préservant l’illustration.
g=[row[:] for row in en]
for y in range(27,53):
 for x in range(42,202):
  p=out[y][x]
  if p[3] or en[y][x][3]:g[y][x]=p
for y in range(163,223):
 for x in range(39,200):
  if en[y][x] in pal:g[y][x]=black
def letter(ch,x,y,w,h):
 shape={(i,j) for i in range(w) for j in range(h) if sum(inside((i+.5)*30/w,(j+.5)*28/h,p) for p in shapes[ch])%2}
 # Diagonal cut through the E echoes the split stencil of the English title.
 if ch=='E' and w>=20:
  for i in range(11):
   for j in [17-i,18-i]:shape.discard((i,j))
 for i,j in shape:
  for u in (-1,0,1):
   for v in (-1,0,1):g[y+j+v][x+i+u]=black
 for i,j in shape:
  p=cream if j<h//2 else metal
  if (i-1,j) not in shape and j>0:p=white if j<h//2 else light
  elif (i,j+1) not in shape:p=edge if j<h//2 else light
  elif (i,j-1) not in shape and j>0:p=light if j>=h//2 else white
  g[y+j][x+i]=p
 # One-pixel fasteners on the narrow line, two on the wide line.
 for u,v in {'M':[(6,3),(24,24)],'A':[],'R':[(6,3),(6,24)],'C':[(5,6),(5,22)],'H':[(6,3),(24,24)],'E':[(6,3),(6,24)],'D':[(6,3),(6,24)],'L':[(6,24)],'O':[(5,22),(25,6)],'T':[(15,24)]}[ch]:
  i=int(u*w/30);j=int(v*h/28);n=2 if w>=22 else 1
  for dx in range(n):
   for dy,p in enumerate([shade,black,light]):
    if (i+dx,j+dy-1) in shape:g[y+j+dy-1][x+i+dx]=p
def line(word,widths,y,h):
 x=(W-sum(widths)-len(widths)+1)//2
 for ch,w in zip(word,widths):
  if ch!=' ':letter(ch,x,y,w,h)
  x+=w+1
line('MARCHE',[31,27,25,22,28,23],163,29)
line('DE LA MORT',[18,16,4,15,20,4,22,18,18,17],195,28)
key='sharedassets40.assets-185'
dest=here/'fr';dest.mkdir(exist_ok=True)
b=pack(g)
(dest/(key+'.rgba')).write_bytes(b)
(dest/(key+'.png')).write_bytes(png(W,H,b))
(here/'militaire.png').write_bytes(zoom(W,H,b,3,(48,45,71)))
(here/'militaire.json').write_text(json.dumps([dict(file=key,fr='COUPLET 4 / MARCHE DE LA MORT',boxes=[[42,27,202,53],[38,162,203,224]])],ensure_ascii=False,indent=1),encoding='utf8')
