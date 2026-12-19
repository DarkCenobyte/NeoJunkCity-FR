from pixels import *
table=catalogue()
sizes={k:v[1:] for k,v in table.items()}
names={v[0]:[k] for k,v in table.items()}
names['Sign'].extend(f'sharedassets30.assets-{i}' for i in SIGN_VARIANTS)
def grid(k,sub='src'):
 w,h=sizes[k]
 b=(here/sub/(k+'.rgba')).read_bytes()
 return [[b[i:i+4] for i in range(y*w*4,(y+1)*w*4,4)] for y in range(h)]
def img(n,i=0,sub='src'):return grid(names[n][i],sub)
def raw(g):return b''.join(map(b''.join,g))
def save(g,n): (here/(n+'.png')).write_bytes(png(len(g[0]),len(g),raw(g)))
def crop(g,b):
 x,y,u,v=b;return [row[x:u] for row in g[y:v]]
def zoom(g,z=1):return [[p for p in row for _ in range(z)] for row in g for _ in range(z)]
def show(gs,z=1,n='ens_show',cols=1):
 w=max(len(g[0]) for g in gs)+4;h=max(len(g) for g in gs)+4
 out=[]
 for i in range(0,len(gs),cols):
  for y in range(h):
   row=[]
   for g in gs[i:i+cols]:
    if y<len(g):row.extend(g[y])
    row.extend([bytes.fromhex('5f5358ff')]*(w-(len(g[0]) if y<len(g) else 0)))
   out.append(row+[bytes(4)]*(w*cols-len(row)))
 save(zoom(out,z),n)
