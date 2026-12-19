"""Dessine les six cartons français sur la grille native du jeu, sans police externe.
Lancer reconstruire.py pour extraire les sources du jeu. Les PNG et les RGBA
sont orientés du haut vers le bas. Les rectangles du manifeste sont semi-ouverts.
"""
import struct, zlib, binascii, json, math
from pathlib import Path
from collections import Counter

here=Path(__file__).resolve().parent/'_travail'
src=here/'src'
dest=here/'fr'
cards=[(2,230,260,29),(10,230,260,284),(27,242,254,14),
       (48,242,271,191),(30,230,260,157),(20,230,260,217)]
names=['VERSET 1 / COBWEB HOTEL','VERSET 2 / PIRATE RADIO',
       'VERSET 3 / CHÂTEAU THORNHEART','VERSET 5 / LE MEILLEUR PETIT BORDEL DES HEARTLANDS',
       'VERSET 6 / L’ABYSSE DE SOLITUDE','LE DERNIER VERSET / MÈRE']
def png(w,h,raw):
 def chunk(tag,b):return struct.pack('>I',len(b))+tag+b+struct.pack('>I',binascii.crc32(tag+b))
 assert len(raw)==4*w*h
 scan=b''.join(b'\0'+raw[p:p+4*w] for p in range(0,len(raw),4*w))
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(scan,9))+chunk(b'IEND',b'')
def col(s):return bytes.fromhex(s+'ff')
def cols(s):return list(map(col,s.split()))
black,white=cols('000000 ffffff')
clear=bytes(4)
def load(i=None):
 b=(src/f'sharedassets{asset}.assets-{i or ident}.rgba').read_bytes()
 assert len(b)==w*h*4
 return [[b[t:t+4] for t in range(j,j+4*w,4)] for j in range(0,len(b),4*w)]
def area(a,b,c,d):return ((x,y) for y in range(b,d) for x in range(a,c))
def dilate(s,r=1):return {(u,v) for x,y in s for u,v in area(x-r,y-r,x+r+1,y+r+1)}
def paint(s,c):
 for x,y in s:g[y][x]=c
def outline(s,c,r=1):paint(dilate(s,r)-set(s),c)
def bounds(s):
 xs,ys=zip(*s)
 return [min(xs),min(ys),max(xs)+1,max(ys)+1]
abc={
'A':[14,17,17,31,17,17,17], 'B':[30,17,17,30,17,17,30],
'C':[15,16,16,16,16,16,15], 'D':[30,17,17,17,17,17,30],
'E':[31,16,16,30,16,16,31], 'F':[31,16,16,30,16,16,16],
'H':[17,17,17,31,17,17,17], 'I':[31,4,4,4,4,4,31],
'L':[16,16,16,16,16,16,31], 'M':[17,27,21,21,17,17,17],
'N':[17,25,29,21,23,19,17], 'O':[14,17,17,17,17,17,14],
'P':[30,17,17,30,16,16,16], 'R':[30,17,17,30,20,18,17],
'S':[15,16,16,14,1,1,30], 'T':[31,4,4,4,4,4,4],
'U':[17,17,17,17,17,17,14], 'V':[17,17,17,17,17,10,4],
'1':[12,4,4,4,4,4,14], '2':[14,17,1,6,8,16,31],
'3':[30,1,1,14,1,1,30], '4':[17,17,17,31,1,1,1], '5':[31,16,16,30,1,1,30],
'6':[14,16,16,30,17,17,14]}
def bit(c,x,y):return abc[c][y]&(16>>x)
def blocks(text,mid,y):
 widths=[15 if c!=' ' else 9 for c in text]
 x=mid-(sum(widths)+3*(len(text)-1))//2
 pts=set()
 for c,b in zip(text,widths):
  if c!=' ':pts.update((x+i,y+j) for i,j in area(0,0,b,21) if bit(c,i//3,j//3))
  x+=b+3
 return pts

def verset(x,y):
 # Le mot garde ses 123 × 21 pixels. Seules les trois colonnes intérieures
 # des lettres gagnent un pixel. Les chiffres et leurs ombres restent fixes.
 cols=[0]*3+[1]*4+[2]*4+[3]*4+[4]*3
 return {(x+21*k+i,y+j) for k,ch in enumerate('VERSET')
         for i,j in area(0,0,18,21) if bit(ch,cols[i],j//3)}

def header(index):
 # Le sommet de l'immeuble du sixième chapitre traverse le titre d'origine.
 a,b,c,d=[(42,20,190,46),(40,16,188,42),(41,10,190,36),(45,6,201,32),
          (43,33,192,57),(25,37,216,94)][index]
 old={(x,y) for x,y in area(a,b,c,d) if en[y][x] in (white,col('fffcff'),black)}
 paint(old,clear)
 if index==5:
  pts=blocks('LE DERNIER',115,40)|verset(54,68)
  pts|={(x+1,y) for x,y in pts}
  outline(pts,black,2);paint(pts,white)
 else:
  left=[39,39,43,45,41][index]
  top=[21,17,11,7,19][index]
  pts=verset(left,top)|blocks('12356'[index],left+145,top)
  for x,y in pts:
   for dx,dy in ((0,1),(-1,1),(-1,2),(0,2)):
    if not g[y+dy][x+dx][3]:g[y+dy][x+dx]=black
  for x,y in pts:
   if index!=4 or en[y][x] in (white,black) or not en[y][x][3]:g[y][x]=white
 limits.append(bounds(old|dilate(pts,2)))

def hotel():pass # Le nom propre conserve son dessin.

def radio():
 # Conserver toute l’illustration PIRATE RADIO. Seul header() remplace VERSE 2.
 assert g[41:]==en[41:] and limits==[[37,15,194,41]]

def mask_ascii(lines,x,y):
 return {(x+i,y+j) for j,s in enumerate(lines) for i,c in enumerate(s) if c!='.'}
def castle():
 # Chapiteaux à empattements condensés pour le fronton étroit.
 glyph={
 'C':['..####.','.######','##...##','##....#','##.....','##.....','##.....','##.....','##....#','##...##','.######','..####.'],
 'H':['###.###','.#...#.','.#...#.','.#...#.','.#...#.','.#####.','.#####.','.#...#.','.#...#.','.#...#.','.#...#.','###.###'],
 'A':['...#...','..###..','..###..','..###..','.##.##.','.##.##.','.##.##.','.#####.','#######','##...##','##...##','##...##'],
 'T':['#######','#######','#..#..#','...#...','...#...','...#...','...#...','...#...','...#...','...#...','...#...','..###..'],
 'E':['#######','######.','.##..#.','.##....','.##....','.####..','.####..','.##....','.##....','.##...#','#######','#######'],
 'U':['###.###','.##..##','.##..##','.##..##','.##..##','.##..##','.##..##','.##..##','.##..##','.##..##','.######','..####.']}
 ink,bg=cols('feffeb 100f14')
 for x,y in area(81,183,158,203):
  if en[y][x]==ink:g[y][x]=bg
 pts=set()
 for j,ch in enumerate('CHATEAU'):
  rows=glyph[ch]
  for u,v in area(0,0,10,18):
   if ch=='H':on=(u in (1,2,7,8) or 7<=v<=9 and 1<=u<=8 or v in (0,17) and u not in (4,5))
   elif ch=='A':
    outer=min(4,(v+1)//4)
    on=u in range(4-outer,6+outer) and (v<=6 or u<=5-outer or u>=4+outer or 11<=v<=13)
   elif ch=='T':on=v<=2 or 4<=u<=6 or v<5 and u in (0,9) or v==17 and 3<=u<=7
   elif ch=='U':on=(v==0 or u in (0,1,2,7,8,9)) and v<15 or v==15 and u in (1,2,3,6,7,8) or v>=16 and 2<=u<=7
   else:on=rows[v*12//18][u*7//10]=='#'
   if on:pts.add((81+j*11+u,185+v))
 pts.update(mask_ascii(['..##..','.####.','##..##'],105,181))
 paint(pts,ink)
 limits.append([81,181,158,203])

def mother():
 # Retrouver les mèches occultées en reprenant les aplats des autres cartons,
 # puis replacer les capitales et les reflets de MOTHER.
 alts=[load(i) for i in [136,179,199,16,181]]
 hair=set(cols('7d9bae 183335 cbe7eb'))
 face=set(cols('e4d4ac e4d5ad e4d6ac e4d5ac ffffff'))
 old={(x,y) for x,y in area(46,158,184,189) if en[y][x] in face}
 for x,y in area(46,156,184,191):
  if en[y][x] not in face|{black}:continue
  if en[y][x]==black and 63<=x<=166 and not any((u,v) in old for u,v in area(x-3,y-3,x+4,y+4)):continue
  samples=[alt[y][x] for alt in alts if alt[y][x] in hair]
  if samples:v=Counter(samples).most_common(1)[0][0]
  elif x<63 or x>166:v=clear
  elif 95<=x<=134 or x in (63,64,165,166):v=black
  else:v=en[154][x] if en[154][x] in hair else col('7d9bae')
  g[y][x]=v
 pts={}
 for u,l,r in [(66,49,77),(97,141,159),(118,161,181),(141,141,159)]:
  for x,y in area(l,158,r,189):
   if en[y][x] in face:pts[x-l+u,y]=en[y][x]
 for x,y in mask_ascii(['#####....','.#####...','..#####..','...#####.','....#####'],100,150):
  pts[x,y]=white if y==150 else col('e4d5ac')
 outline(pts,black,2)
 for (x,y),c in pts.items():g[y][x]=c
 limits.append([46,148,184,191])

def abyss():
 # Les cinq premières lettres sont exactement celles de la VO, déplacées
 # ensemble de dix pixels pour loger le E final sans les comprimer.
 light,mid,deep=cols('c4fdff 7ee2e5 00c5d7')
 ink={light,mid,deep}
 navy=col('072450')
 back=set(cols('072450 0a183d 094d72 006088 146d9f 016d91 018aae 00203b 0a224f 133c71'))
 others=[load(n) for n in (122,152,96,66,158,179)]
 word={}
 for x,y in area(53,162,172,205):
  if en[y][x] in ink and (y<192 or x<96):word[x-10,y]=en[y][x]
 assert len(word)==1954
 # Retirer le contour de l'ancien T et la pointe du A qui débordaient
 # du losange. Son arête gauche se retrouve sur les cartons officiels.
 for y in range(145,209):
  edge=max(60,y-126)
  for x in range(49,edge):
   if g[y][x][3]:g[y][x]=clear
  g[y][edge]=black
 for x,y in area(60,148,172,206):
  if g[y][x] not in ink or (y>=194 and x>=108):continue
  options=[a[y][x] for a in others if a[y][x] in back]
  if 162<=y<=184:
   # Prolonger les traits des immeubles qui plongent derrière le titre.
   t=y-162
   if y<169 and en[161][x] in back and (x<95 or 93+t*2<=x<=140-t*2):v=en[161][x]
   else:v=navy
  elif options:v=Counter(options).most_common(1)[0][0]
  else:v=col('0a183d' if y>181 else '072450')
  g[y][x]=v
 # E taillé en biseau comme celui de THE. Respecter les deux lignes
 # de changement de teinte et l'inversion du liseré sous la surface.
 face=set()
 for y in range(163,191):
  n=(14+min(y-163,3) if y<=168 else 13 if 175<=y<=179 else
     14+min(y-186,3) if y>=186 else 4)
  face.update((165+x,y) for x in range(n))
 edge={(x+u,y+v) for x,y in face for u,v in ((-1,0),(1,0),(0,-1),(0,1))}-face
 for x,y in face:word[x,y]=light if y<178 else mid if y<182 else deep
 for x,y in edge:word[x,y]=deep if y<182 else mid
 # L' au-dessus du A. Le pied suit la coupe oblique du petit E anglais.
 tiny=mask_ascii(['##.........##','##.........##','##.........##','##........##.','##........#..','##...........','##...........','##...........','##...........','#######......','########.....'],57,149)
 rim={(x+u,y+v) for x,y in tiny for u,v in ((-1,0),(1,0),(0,-1),(0,1))}-tiny
 for x,y in tiny:word[x,y]=light if y<154 else mid if y==154 else deep
 for x,y in rim:word[x,y]=deep if y<155 else mid
 # Là où les lettres débordent, prolonger le fond bleu et son filet noir.
 fill=dilate(word,2)
 for x,y in dilate(fill)-fill:
  if not g[y][x][3]:g[y][x]=black
 for x,y in fill:
  if not g[y][x][3] or g[y][x] in (black,col('241d16')):g[y][x]=navy
 for (x,y),v in word.items():g[y][x]=v
 # Copier le D et le E du mot SOLITUDE à la place de OF.
 for a,b in ((137,97),(142,102)):
  for x,y in area(a,194,a+(4 if a==137 else 3),200):
   if en[y][x] in ink:g[y][b+x-a]=en[y][x]
 limits.extend([[49,145,94,162],[40,159,186,195],[40,194,95,209],[97,194,105,200]])

def components(s):
 s=set(s)
 while s:
  q=[s.pop()];group=set()
  while q:
   p=q.pop();group.add(p)
   t=dilate({p})&s
   q.extend(t);s-=t
  yield group

def western():
 bg,rim,top,lit,base,orange,red=cols('33182f 391f31 fefbc3 fffce8 f9ffe8 fc8832 bc2f2c')
 # La frise courbe tricolore entre les deux lignes appartient à l'enseigne.
 # La détacher du lettrage par composantes connexes pour la garder intacte.
 ink={top,lit,base,orange,red}
 old={(x,y) for x,y in area(24,110,214,194) if en[y][x] in ink}
 stripe=next(c for c in components(old) if bounds(c)==[56,170,184,180])
 old-=stripe
 old={(x,y) for x,y in old if not (y>=176 and x>=93 and en[y][x]==base)}
 wood=set(cols('542442 985c6c 7c4151 c8899a'))
 for x,y in old:
  g[y][x]=rim if y>=176 and en[y][x]==base else bg
 # Remettre du bois à la place des ombres de l'ancien E et du W.
 # Prolonger les veines de la même planche depuis son bord visible.
 for x,y in area(23,128,215,188):
  if x not in range(23,39) and x<194:continue
  if en[y][x] not in ink|{bg,rim}:continue
  start=23 if x<39 else 215
  step=1 if x<39 else -1
  plane=[en[y][start+step*q] for q in range(9) if en[y][start+step*q] in wood]
  if plane:g[y][x]=plane[(abs(x-start)//4)%len(plane)]
 # Grandes capitales à empattements de bois, avec taille en diamant,
 # jambages massifs, face en deux tons et relief orange et rouge.
 glyph={
 'B':['##########...','############.','.###########.','..###....####','..###....####','..###....####','..###....####','..###...####.','.##########..','############.','.############','..###....####','..###....####','..###....####','..###....####','..###...####.','.###########.','###########..'],
 'O':['....#####....','..#########..','.###########.','.####...####.','####.....####','####.....####','####.....####','####.....####','####.....####','####.....####','####.....####','####.....####','####.....####','####.....####','.####...####.','.###########.','..#########..','....#####....'],
 'R':['##########...','############.','.############','..###....####','..###....####','..###....####','..###....####','..###...####.','.##########..','##########...','.#########...','..###..####..','..###..####..','..###...####.','..###...####.','..###....####','.#####...####','#######..####'],
 'D':['#########....','###########..','.###########.','..###...####.','..###....####','..###....####','..###....####','..###....####','.####....####','#####....####','.####....####','..###....####','..###....####','..###....####','..###...####.','.###########.','###########..','#########....'],
 'E':['#############','#############','.############','..###.....###','..###......##','..###.......#','..###....#...','..###...##...','.#########...','##########...','.####...##...','..###....#...','..###.......#','..###......##','..###.....###','.############','#############','#############'],
 'L':['########.....','########.....','..####.......','..####.......','..####.......','..####.......','..####.......','..####.......','.#####.......','######.......','.#####.......','..####.......','..####......#','..####.....##','..####....###','.############','#############','#############']}
 def curve(x):return ((x-119)/92)**2
 points=set()
 for j,c in enumerate('BORDEL'):
  for u in range(28):
   x=27+j*31+u
   y0=130+round(2*curve(x));h0=29+round(15*curve(x))
   for v in range(h0):
    if glyph[c][min(17,int((v+.5)*18/h0))][int((u+.5)*13/28)]=='#':points.add((x,y0+v))
 wall={(x,y+d) for x,y in points for d in range(1,8)}
 outline(wall|points,rim,2)
 paint(wall,red)
 paint({(x,y+d) for x,y in points for d in range(1,5)},orange)
 for x,y in points:g[y][x]=top if y<150+round(4*curve(x)) else lit
 # Conserver le mot HEARTLANDS à sa place, jusqu'au dernier pixel de bois.
 # Effacer seulement IN THE et son filet prune. À gauche, prolonger la
 # veine visible. Plus loin, reprendre le bois sombre derrière les lettres.
 ancien={(x,y) for x,y in area(54,178,90,193) if en[y][x]==base}
 for x,y in dilate(ancien):
  if en[y][x] in (rim,base):
   g[y][x]=en[y][53] if x<58 and en[y][53] in wood else col('542442')
 def copie(x,y,w,h,c=top):
  return [''.join('#' if en[v][u]==c else '.' for u in range(x,x+w)) for v in range(y,y+h)]
 # La VO dessine chaque capitale à sa place sur l'arc. Reprendre ses
 # variantes de E, L, I et T. Les nouveaux jambages suivent le B de BEST.
 e=copie(100,112,7,11)
 l=copie(130,111,7,12)
 m=['###...###','####.####','####.####','#########','###.#.###','###.#.###']+['###...###']*5
 u=['###...##']*9+['###..###','.######.','..####..']
 r=copie(90,113,8,6)+['#####...','######..','###.###.','###.###.','###..###','###..###']
 p=['######.','#######','###..##','###..##','###..##','#######','######.']+['###....']*5
 haut=[
  (58,116,['.##....']+l[:8]+['#######','#######','#####..']),
  (66,115,copie(78,114,7,11)),
  (77,114,m),(87,113,e),(95,112,copie(140,111,3,11)),
  (99,112,l[1:]),(107,111,l),(115,111,e[:4]+[e[4]]+e[4:]),
  (123,111,u),(132,111,r),
  (144,112,p),(152,113,copie(173,117,7,10)+['....###']),
  (160,114,copie(154,113,8,12)),(169,115,copie(140,111,3,12)),
  (173,116,copie(154,113,8,12))]
 pts=set().union(*(mask_ascii(rows,x,y) for x,y,rows in haut))
 # Deux petites contreformes de l'ancien B étaient plus foncées.
 for x,y in area(90,113,98,124):
  if g[y][x]==rim:g[y][x]=bg
 outline(pts,bg)
 paint(pts,top)
 # DES emploie exactement le D, le E et le S de HEARTLANDS. Leurs
 # hauteurs différentes suivent la montée du filet orange.
 bas=[(60,180,166,179,8,13),(70,178,103,176,7,14),(79,178,175,181,8,12)]
 pts=set().union(*(mask_ascii(copie(a,b,w,h,base),x,y) for x,y,a,b,w,h in bas))
 outline(pts,rim)
 paint(pts,base)
 for x,y in stripe:g[y][x]=en[y][x]
 limits.extend([[54,110,186,129],[23,128,216,188],[48,174,192,195]])

def main():
 global w,h,asset,ident,en,g,limits
 dest.mkdir(exist_ok=True)
 manifest=[]
 previews=[]
 for i,((asset,w,h,ident),draw) in enumerate(zip(cards,[hotel,radio,castle,western,abyss,mother])):
  en=load();g=[row[:] for row in en];limits=[]
  header(i);draw()
  key=f'sharedassets{asset}.assets-{ident}'
  changed={(x,y) for x,y in area(0,0,w,h) if en[y][x]!=g[y][x]}
  inside=set().union(*(set(area(*box)) for box in limits))
  assert changed and not changed-inside,(key,bounds(changed-inside) if changed-inside else None)
  manifest.append(dict(file=key,fr=names[i],boxes=limits))
  raw=b''.join(b''.join(row) for row in g)
  (dest/(key+'.rgba')).write_bytes(raw)
  (dest/(key+'.png')).write_bytes(png(w,h,raw))
  previews.append((en,g))
  print(key,len(changed),limits)
 (here/'chapitres.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 # Planche de contrôle originale et française à l'échelle 1:1.
 W,H=4*250,3*276
 b=[[col('332e49')]*W for y in range(H)]
 for i,pair in enumerate(previews):
  for j,t in enumerate(pair):
   for y,row in enumerate(t):
    for x,c in enumerate(row):
     if c[3]:b[(i//2)*276+y][(i%2*2+j)*250+x]=c
 (here/'chap_avant_apres.png').write_bytes(png(W,H,b''.join(b''.join(row) for row in b)))
if __name__=='__main__':main()
