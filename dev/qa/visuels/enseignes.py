"""Retouches manuelles des sprites en résolution native. Aucune interpolation."""
from ens_data import *
from pathlib import Path
def c(s):return bytes.fromhex(s+'ff')
def colors(s):return list(map(c,s.split()))
def pts(b):
 a,d,e,f=b
 for y in range(d,f):
  for x in range(a,e):yield x,y
def fill(g,b,col):
 for x,y in pts(b):g[y][x]=col
def box(g,b,col):
 x,y,u,v=b
 for a,d in pts(b):
  if a in (x,u-1) or d in (y,v-1):g[d][a]=col
def draw(g,mask,x,y,col):
 for i,j in mask:g[y+j][x+i]=col
def bitmap(rows):
 return {(x,y) for y,r in enumerate(rows) for x,p in enumerate(r) if p not in '0. '}
def digit(rows,w):
 return bitmap([f'{r:0{w}b}' for r in rows])
def typeset(txt,abc,space=3,gap=1):
 out=set();x=0
 for t in txt:
  if t==' ':x+=space-gap;continue
  p,w=abc[t];out.update((i+x,j) for i,j in p);x+=w+gap
 return out,x-gap
def font(rows):
 return {k:(digit(m,w),w) for k,(w,m) in rows.items()}
def compact(h):
 # Alphabet des timbres et des planches en bois. La chasse des I reste étroite.
 t={'A':[7,5,5,7,5,5,5],'B':[6,5,5,6,5,5,6],
 'C':[7,4,4,4,4,4,7],'D':[6,5,5,5,5,5,6],'E':[7,4,4,6,4,4,7],
 'I':[1]*7,'L':[4]*6+[7],'M':[5,7,7,5,5,5,5],'N':[5,5,5,7,7,5,5],
 'O':[7,5,5,5,5,5,7],'P':[7,5,5,7,4,4,4],'R':[7,5,5,6,6,5,5],
 'S':[7,4,4,7,1,1,7],'T':[7,2,2,2,2,2,2],'U':[5,5,5,5,5,5,7],
 'V':[5,5,5,5,5,5,2],'Z':[7,1,1,2,4,4,7]}
 ix={5:[0,1,3,5,6],6:[0,1,3,4,5,6],7:list(range(7)),8:[0,1,2,3,4,5,5,6],9:[0,1,2,2,3,4,5,5,6]}[h]
 f=font({k:(1 if k=='I' else 3,[r[i] for i in ix]) for k,r in t.items()})
 f['N']=font({'N':(4,[9]+[13]*(h//2-1)+[11]*(h-h//2-1)+[9])})['N']
 return f
manifest=[];made={}
def emit(n,g,fr,*boxes):
 k=names[n][0];orig=img(n);w,h=sizes[k]
 delta={(x,y) for y,row in enumerate(orig) for x,p in enumerate(row) if p!=g[y][x]}
 assert delta and len(g)==h and all(len(row)==w for row in g)
 allowed={p for b in boxes for p in pts(b)}
 assert delta<=allowed,(n,list(delta-allowed)[:10])
 assert all(g[y][x][3]==orig[y][x][3] for x,y in delta)
 print(k,fr,len(delta))
 (here/'fr').mkdir(exist_ok=True)
 (here/'fr'/(k+'.rgba')).write_bytes(raw(g))
 save(g,'fr/'+k);manifest.append(dict(file=k,fr=fr,boxes=boxes));made[n]=g
def courier():
 paper,red,light,dim,ink,white,blue=colors('f2ecb0 cf6767 ec9b9b b44e4e cf2b2b eef0f2 57738c')
 # Le même timbre chevauche le rabat fermé. Une fois ouvert, il n'en reste
 # que la portion du bas, décalée de 21 pixels, comme sur le dessin original.
 n='Mailbox_LetterA';g=img(n);h=img(n+'_open')
 stamp=(32,8,59,30)
 for x,y in pts(stamp):
  if g[y][x] in (red,dim,light):g[y][x]={red:paper,dim:c('a19a53'),light:c('fffde8')}[g[y][x]]
  if h[y+21][x]==red:h[y+21][x]=paper
 border={(x,y) for x,y in pts(stamp) if (x in (32,58) and 10<=y<=27) or (y in (8,29) and 34<=x<=56) or (x in (33,57) and y in (9,28))}
 for t,y,height in [('EN',10,8),('RETARD',19,9)]:
  mask,w=typeset(t,compact(height));border.update((45-w//2+i,y+j) for i,j in mask)
 for x,y in border:
  seam=21-(abs(2*x-77)+1)//4
  g[y][x]=[light,dim][y-seam] if seam<=y<=seam+1 else red
  if y>seam+1:h[y+21][x]=red
 emit(n,g,'EN RETARD',stamp)
 for letter in 'AB':
  for hot in (False,True):
   n='Mailbox_Letter'+letter+'_open'+('Hotspot' if hot else '')
   g=h if n=='Mailbox_LetterA_open' else img(n)
   if letter=='A':
    x,y=(34,3) if hot else (39,10);t='EN RETARD';height=7
   else:x,y=(33,2) if hot else (39,11);t='DERNIER AVIS';height=6
   mask,w=typeset(t,compact(height),space=4)
   r=(w+3)//2
   b=x-r,y,x+r+1,y+height+4
   fill(g,b,white);box(g,b,ink)
   draw(g,mask,x-w//2,y+2,ink)
   if letter=='A':
    # Espace entre le timbre élargi et les tirets qui l'encadrent.
    fill(g,(x-r-1,y+5,x-r,y+6),white);fill(g,(x+r+1,y+5,x+r+2,y+6),white)
    b=x-r-1,y,x+r+2,y+height+4
   else:
    # Déplacer uniquement le point d'exclamation gauche et garder un blanc.
    for j in range(y+1,y+9):
     g[j][x-26:x-23]=g[j][x-25:x-23]+[white]
    b=x-26,y,x+r+1,y+height+4
   emit(n,g,t,b,*([(32,34,59,51)] if n=='Mailbox_LetterA_open' else []))
 n='Mailbox_LetterC_open';g=img(n);b=23,13,48,18;fill(g,b,white)
 f=font({'P':(4,[14,9,14,8,8]),'O':(4,[15,9,9,9,15]),'N':(4,[9,13,13,11,9]),'T':(5,[31,4,4,4,4])})
 m,w=typeset('PONT',f);draw(g,m,36-w//2,13,blue)
 emit(n,g,'PONT · IMPORTANT',b)
 for letter,b,dx,dy in [('A',(18,10,61,21),5,7),('B',(13,11,66,21),6,9)]:
  n='Mailbox_Letter'+letter+'_open'
  assert crop(made[n],b)==crop(made[n+'Hotspot'],(b[0]-dx,b[1]-dy,b[2]-dx,b[3]-dy))


def wood():
 n='desert_sign';g=img(n)
 # Garder cinq des lettres originales et laisser une ligne libre sous l'accent.
 for x in range(17,21):g[18][x]=c('b07b42')
 for x,y in pts((17,19,21,24)):g[y][x]=c('a06e38')
 draw(g,digit([7,4,6,4,7],3),18,19,c('eac5c5'))
 g[17][20]=c('eac5c5');g[18][19]=c('c98585')
 emit(n,g,'DÉSERT',(17,17,21,24))
 n='normalhole';g=img(n)
 a,b,d,e,ink,shadow1,shadow2=colors('a06e38 b07b42 744b1f 5d3b16 fdf3e9 daba98 ead7c3')
 boxes=[(12,13,38,28),(59,3,88,22)]
 # Reconstituer le grain et les raccords des lattes uniquement sous la peinture.
 for area in boxes:
  for x,y in pts(area):
   if g[y][x] not in (ink,shadow1,shadow2):continue
   bg=a
   if x<40:
    if y in (16,23):bg=d
   else:
    if y==5:bg=e if 65<=x<82 else d
    if y==6:bg=b
    if y==11 and x>=73:bg=e if x<83 else d
    if y==12:bg=d if x<70 or 79<=x<=82 else (e if x<73 else b)
    if y==17 and x<72:bg=e if x>=65 else d
    if y==18:bg=b if x<72 else (e if x<80 else d)
    if y==19 and x>=73:bg=b
   g[y][x]=bg
 for t,cx,base,h in [('RIEN DE',25,13,7),('BIZARRE',25,21,6),('TROU',73,3,8),('NORMAL',73,14,8)]:
  f=compact(h)
  f['M']=font({'M':(5,[17,27,27,21,21,17,17,17])})['M']
  if t=='TROU':
   f.update(font({'T':(5,[31]+[4]*7),'R':(4,[14,9,9,14,10,9,9,9]),'O':(4,[6]+[9]*6+[6]),'U':(4,[9]*7+[6])}))
  if t=='BIZARRE':f.update(font({'Z':(3,[7,1,2,2,4,7]),'E':(2,[3,2,3,2,2,3])}))
  m,w=typeset(t,f,space=3,gap=2 if t=='TROU' else 1)
  for i,j in m:
   x=cx-w//2+i;y=base+j
   g[y][x]=(shadow1 if x<40 else shadow2) if g[y][x] in (d,e) else ink
 emit(n,g,'RIEN DE BIZARRE · TROU NORMAL',*boxes)
def meeting():
 n='Sign';g=img(n)
 blue,light,ink,shade=colors('c8deff e8f1ff 2c2c2c 6e7aa8')
 others=[img(n,i) for i in range(1,9)]
 b=(20,52,58,83)
 for x,y in pts(b):
  if g[y][x] not in (ink,shade):continue
  samples=[a[y][x] for a in others if a[y][x] in (blue,light)]
  g[y][x]=collections.Counter(samples).most_common(1)[0][0] if samples else (light if x<46 else blue)
 f=font({'R':(5,[30,17,17,30,20,18,17,17]),'é':(4,[2,4,0,6,9,15,8,7]),'u':(4,[0,0,0,9,9,9,9,7]),
 'n':(4,[0,0,0,14,9,9,9,9]),'i':(1,[0,1,0,1,1,1,1,1]),'o':(4,[0,0,0,6,9,9,9,6]),
 'd':(4,[1,1,1,7,9,9,9,7]),'e':(4,[0,0,0,6,9,15,8,7]),'s':(4,[0,0,0,7,8,6,1,14]),
 'm':(5,[0,0,0,26,21,21,21,21]),'t':(3,[0,2,2,7,2,2,2,1]),'a':(4,[0,0,0,6,1,7,9,7])})
 f.update(font({'s':(4,[0,0,7,8,8,6,1,14]),'é':(4,[2,4,0,6,9,15,8,7])}))
 for j,(t,base) in enumerate([('Réunion',56),('des',65),('mutants',74)]):
  m,w=typeset(t,f);p=set();left=39-w//2
  for letter in t:
   mask,advance=f[letter]
   for i,d in mask:
    x=left+i;y=base+d-(left+advance//2-22)//7
    assert g[y][x] in (blue,light),(x,y,g[y][x])
    p.add((x,y))
   left+=advance+1
  for x,y in p:
   g[y][x]=shade if (x,y+1) not in p and (x+y)%5==0 else ink
 emit(n,g,'Réunion des mutants',b)
def wanted():
 n='ratwanted';g=img(n)
 f=font({'R':(8,[252,254,195,195,195,254,252,204,198,199,195,195]),
 'E':(7,[127,127,96,96,96,126,126,96,96,96,127,127]),
 'C':(8,[63,127,224,192,192,192,192,192,192,224,127,63]),
 'H':(8,[195,195,195,195,195,255,255,195,195,195,195,195])})
 p,w=typeset('RECHERCHEE',f)
 accent=typeset('RECHERCH',f)[1]+1
 p.update((accent+x,y) for x,y in [(4,-3),(5,-3),(6,-3),(3,-2),(4,-2),(5,-2)])
 b=(25,18,115,34);navy,bright,mid=colors('111e55 9ecbff 61abff')
 assert all(g[y][x] in (navy,bright,mid) for x,y in pts(b))
 fill(g,b,navy)
 for x,y in p:
  # Reflets irréguliers dans le bleu du lettrage original.
  hilite=(x-2*y)%32 in range(6,10) or (x+3*y)%47 in (5,6)
  edge=(x-1,y) not in p and (x//8+y//4)%3!=1
  g[y+22][70-w//2+x]=mid if hilite or edge else bright
 emit(n,g,'RECHERCHÉE',b)

def crime():
 n='crimestore';g=img(n)
 dark,slate,glow,brick,rust,sand=colors('001616 475663 d6b993 ad5b48 ca8676 cfa08a')
 # Le viseur de la VO occupe les colonnes 41 à 53. Son reflet est conservé.
 boxes=[(2,3,41,17),(54,5,96,17)]
 for x,y in set().union(*(set(pts(b)) for b in boxes)):
  if y>=5:g[y][x]=brick if y==5 else rust if y<8 else sand if y<16 else glow
 f=font({
 'M':(6,[33,51,51,63,63,45,45,33,33,33,33]),
 'A':(5,[14,31,27,27,27,31,31,27,27,27,27]),
 'R':(5,[30,31,27,27,31,30,28,30,30,27,27]),
 'C':(5,[15,31,24,24,24,24,24,24,24,31,15]),
 'H':(5,[27,27,27,27,31,31,27,27,27,27,27]),
 'E':(4,[15,15,12,12,14,14,12,12,12,15,15]),
 'D':(5,[30,31,27,27,27,27,27,27,27,31,30]),
 'U':(5,[27]*9+[31,14]),'I':(2,[3]*11)})
 p=set()
 for txt,x in [('MARCHE',4),('DU CRIME',55)]:
  m,w=typeset(txt,f);p.update((x+i,6+d) for i,d in m)
  if txt=='MARCHE':
   p.update((x+w+i,y) for i,y in [(-2,3),(-1,3),(-3,4),(-2,4)])
 for x,y in p:
  if (x+1,y) not in p:g[y][x+1]=glow
 for x,y in p:g[y][x]=dark if y<8 else slate
 emit(n,g,'MARCHÉ ⊕ DU CRIME',*boxes)
def lab():
 n='roboticsbaysign';g=img(n);b=(8,5,123,16)
 bg,ink=colors('60d4b4 4ebf94');fill(g,b,bg)
 f=font({
 'L':(6,[48]*8+[63,63]),'A':(6,[30,63,51,51,63,63,51,51,51,51]),
 'B':(6,[62,63,51,51,62,62,51,51,63,62]),
 'O':(6,[30,63]+[51]*6+[63,30]),
 'D':(6,[60,62,55]+[51]*4+[55,62,60]),
 'E':(6,[63,63,48,48,62,62,48,48,63,63]),
 'R':(6,[62,63,51,51,62,62,54,55,51,51]),
 'T':(6,[63,63]+[12]*8),'I':(6,[63,63]+[12]*6+[63,63]),
 'Q':(7,[60,126,102,102,102,102,102,110,126,62,3]),
 'U':(6,[51]*8+[63,30])})
 m,w=typeset('LABO DE ROBOTIQUE',f,space=4);draw(g,m,(130-w)//2,5,ink)
 emit(n,g,'LABO DE ROBOTIQUE',b)
def main():
 courier();wood();meeting();wanted();crime();lab()
 (here/'enseignes.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 # Planche avant/après en pixels entiers. Les zones transparentes restent transparentes.
 gs=[]
 frames={'Mailbox_LetterA_open':(7,7,71,52),'Mailbox_LetterB_open':(7,9,71,23),
         'Mailbox_LetterC_open':(2,8,74,50),'Sign':(14,42,66,100),
         'ratwanted':(12,8,128,44),'normalhole':(0,0,100,36)}
 for n,g in made.items():
  for view in (img(n),g):gs.append(crop(view,frames[n]) if n in frames else view)
 show(gs,3,'ens_comparaison',4)
if __name__=='__main__':main()
