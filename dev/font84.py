"""Extend the game's own Electronic Highway Sign outlines. No external font data."""
import hashlib, struct, unicodedata
from struct import pack, unpack_from, pack_into

def pad(b):
    return b + bytes(-len(b) % 4)

def checksum(b):
    return sum(x for x, in struct.iter_unpack('>I', pad(b))) & 0xffffffff

def u16(b, i):
    return unpack_from('>H', b, i)[0]

def readmap(b):
    # Both Unicode subtables of this specific font use format 4.
    assert u16(b,0)==4
    n=u16(b,6)//2
    out={}
    for i in range(n-1):
        hi=u16(b,14+2*i)
        lo=u16(b,16+2*n+2*i)
        d=u16(b,16+4*n+2*i)
        p=16+6*n+2*i
        r=u16(b,p)
        for c in range(lo,hi+1):
            g=u16(b,p+r+2*(c-lo)) if r else c
            if g: out[c]=(g+d)&65535
    return out

def cmap(mapping,mac):
    items=sorted(mapping.items())+[(65535,0)]
    n=len(items)
    k=n.bit_length()-1
    ids=b''.join(pack('>H',c) for c,_ in items)
    d=b''.join(pack('>H',(g-c)&65535) for c,g in items)
    s=pack('>7H',4,16+8*n,0,2*n,2<<k,k,2*n-(2<<k))+ids+bytes(2)+ids+d+bytes(2*n)
    assert readmap(s)==mapping
    return pack('>HHHHIHHIHHI',0,3,0,3,28,1,0,28+len(s),3,1,28)+s+mac

def dots(rects):
    pts=[p for x,y,w,h in rects for p in [(x,y),(x,y+h),(x+w,y+h),(x+w,y)]]
    xs,ys=zip(*pts)
    n=len(rects)
    def steps(a):
        return b''.join(pack('>h',v-u) for u,v in zip((0,)+a,a))
    return (pack('>5h',n,min(xs),min(ys),max(xs),max(ys))+
            b''.join(pack('>H',4*i+3) for i in range(n))+bytes(2)+
            bytes([1])*len(pts)+steps(xs)+steps(ys))

def matrix(pattern):
    # Seven rows, same square size, side bearings and pitch as the existing capitals.
    rows=pattern.split('/')
    return dots([(72+round(x*151.5),73+round((6-y)*151.5),137,137)
                 for y,row in enumerate(rows) for x,ch in enumerate(row) if ch=='#'])

def extend(src):
    assert hashlib.sha256(src).hexdigest()=='09c9c0e13ed67bf202a61057afb0b6e4feb4241e74561624a2ed6cf03307ec3c'
    tables={k:bytearray(src[o:o+n]) for k,_,o,n in struct.iter_unpack('>4sIII',src[12:12+16*u16(src,4)])}
    cm=tables[b'cmap']
    ms,mac,uni=[unpack_from('>I',cm,i)[0] for i in (8,16,24)]
    mapping=readmap(cm[uni:])
    assert mapping==readmap(cm[ms:])
    head,hhea,maxp=[tables[k] for k in (b'head',b'hhea',b'maxp')]
    n=u16(maxp,4)
    count=u16(hhea,34)
    hm=tables[b'hmtx']
    metrics=[unpack_from('>Hh',hm,4*i) if i<count else
             (u16(hm,4*count-4),unpack_from('>h',hm,4*count+2*(i-count))[0]) for i in range(n)]
    loc=[2*u16(tables[b'loca'],2*i) for i in range(n+1)]
    glyf=tables[b'glyf'][:loc[-1]]
    def bounds(i):
        return unpack_from('>4h',glyf,loc[i]+2)
    def add(g,advance=857):
        glyf.extend(pad(g))
        loc.append(len(glyf))
        metrics.append((advance,unpack_from('>h',g,2)[0]))
        return len(metrics)-1
    # A compact second row keeps accents clear of the preceding baseline.
    marks={
        '\u0301':[(392,1171,111,111),(515,1294,111,111)],
        '\u0300':[(392,1171,111,111),(269,1294,111,111)],
        '\u0302':[(258,1171,115,115),(388,1299,115,115),(518,1171,115,115)],
        '\u0308':[(225,1184,137,137),(527,1184,137,137)],
        '\u0327':[(391,-48,110,110),(277,-171,110,110)],
        '\u0303':[(200,1171,111,111),(322,1294,111,111),(444,1171,111,111),(566,1294,111,111)]}
    accents={k:add(dots(r)) for k,r in marks.items()}
    for c in 'ÀÁÂÃÄÇÈÉÊËÌÍÎÏÑÒÓÔÕÖÙÚÛÜÝŸ':
        base,mark=unicodedata.normalize('NFD',c)
        a,b=mapping[ord(base)],accents[mark]
        x,y,r,t=bounds(a)
        X,Y,R,T=bounds(b)
        # Composite references the actual original glyph, including its hinting.
        g=add(pack('>5hHHhhHHhh',-1,min(x,X),min(y,Y),max(r,R),max(t,T),
                   0x23,a,0,0,3,b,0,0))
        mapping[ord(c)]=mapping[ord(c.lower())]=g
    designs={
        'Œ':('.########/#...#..../#...#..../#...####./#...#..../#...#..../.########',1463),
        'Æ':('..#######/.#..#..../#...#..../########./#...#..../#...#..../#...#####',1463),
        '«':('/..#.#/.#.#./#.#../.#.#./..#.#',857),
        '»':('/#.#../.#.#./..#.#/.#.#./#.#..',857),
        '°':('.###./.#.#./.###.',857),
        '·':('///..#',857),
        '×':('/#...#/.#.#./..#../.#.#./#...#',857),
        '…':('//////.#.#.#',1009),
        '–':('///#####',857),
        '—':('///#########',1463),
        '♪':('...#./...##/...#./...#./.###./####./.##..',857),
        '♫':('.####/.#..#/.####/.#..#/.#.##/##.##/##...',857)}
    for c,(pattern,advance) in designs.items():
        mapping[ord(c)]=mapping[ord(c.lower())]=add(matrix(pattern),advance)
    for c,base in zip('’‘“”\u00a0\u202f‐‑−',"""''""  ---"""):
        mapping[ord(c)]=mapping[ord(base)]
    tables[b'cmap']=cmap(mapping,cm[mac:mac+u16(cm,mac+2)])
    tables[b'glyf']=glyf
    tables[b'loca']=b''.join(pack('>I',i) for i in loc)
    tables[b'hmtx']=b''.join(pack('>Hh',*m) for m in metrics)
    # Retain original PostScript glyph names and add standard .notdef entries.
    post=tables[b'post']
    assert u16(post,32)==n
    post[34+2*n:34+2*n]=bytes(2*(len(metrics)-n))
    pack_into('>H',post,32,len(metrics))
    boxes=[bounds(i) for i in range(len(metrics)) if loc[i]!=loc[i+1]]
    l,b,r,t=zip(*boxes)
    pack_into('>4h',head,36,min(l),min(b),max(r),max(t))
    pack_into('>h',head,50,1)
    pack_into('>I',head,8,0)
    pack_into('>H',tables[b'OS/2'],74,max(t))
    pack_into('>H',tables[b'OS/2'],66,max(mapping))
    pack_into('>HhhH',hhea,10,max(a for a,_ in metrics),min(l),
              min(a-bounds(i)[2] for i,(a,_) in enumerate(metrics) if loc[i]!=loc[i+1]),max(r))
    pack_into('>H',hhea,34,len(metrics))
    pack_into('>5H',maxp,4,len(metrics),160,40,128,32)
    pack_into('>HH',maxp,28,2,1)
    header=bytearray(src[:12])
    data=bytearray()
    for k,v in sorted(tables.items()):
        pos=12+16*len(tables)+len(data)
        if k==b'head': adjust=pos+8
        header.extend(pack('>4sIII',k,checksum(v),pos,len(v)))
        data.extend(pad(v))
    out=header+data
    pack_into('>I',out,adjust,(0xb1b0afba-checksum(out))&0xffffffff)
    assert checksum(out)==0xb1b0afba
    return bytes(out)

def operations(src,obj,patch_edits,match):
    rows=list(obj(src))
    _,kind,start,size,index=next(row for row in rows if row[0]==841)
    assert kind==128
    p=start+96
    n=unpack_from('<I',src,p-4)[0]
    assert n%4==0
    new=extend(src[p:p+n])
    growth=len(new)-n
    shift=growth+(-(size+growth))%8-(-size)%8
    edits=[(24,8,pack('>Q',len(src)+shift)),(index+16,4,pack('<I',size+growth)),
           (p-4,4,pack('<I',len(new))),(p,n,new),
           (start+size,(-size)%8,bytes((-(size+growth))%8))]
    for _,_,off,_,idx in rows:
        if off>start:
            edits.append((idx+8,8,pack('<q',unpack_from('<q',src,idx+8)[0]+shift)))
    for op in patch_edits(src,sorted(edits)):
        if op is new:
            for piece in match(src[p:p+n],new):
                yield (p+piece[0],piece[1]) if isinstance(piece,tuple) else piece
        else: yield op

def verify(src,dst,obj):
    before,after=list(obj(src)),list(obj(dst))
    assert len(before)==len(after) and unpack_from('>Q',dst,24)[0]==len(dst)
    for (i,c,p,n,_),(j,k,q,m,_) in zip(before,after):
        assert (i,c)==(j,k) and q%8==0
        if i!=841:
            assert memoryview(src)[p:p+n]==memoryview(dst)[q:q+m]
        else:
            a=unpack_from('<I',src,p+92)[0]
            b=unpack_from('<I',dst,q+92)[0]
            assert src[p:p+92]==dst[q:q+92] and src[p+96+a:p+n]==dst[q+96+b:q+m]
            assert dst[q+96:q+96+b]==extend(src[p+96:p+96+a])
