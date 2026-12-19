"""Build an uncompressed Unity 2021 title scene with a tenth native language button."""
import sys, struct, pathlib
P = pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
from unity import obj, D, string

def u32(v): return struct.pack('<I',v)
def ref(v): return struct.pack('<iq',0,v)
def label(s):
    b=s.encode()
    return u32(len(b))+b+bytes(-len(b)%4)

def create(src):
    rows=list(obj(src))
    meta,size,base=struct.unpack_from('>IQQ',src,20)
    assert size==len(src)
    idx={id:(c,src[o:o+n],i) for id,c,o,n,i in rows}
    # Unity aligns object records to 4 bytes. Their count immediately precedes them.
    pos=rows[0][-1]
    assert src[pos-6:pos-2]==u32(len(rows))
    # Clone the Portuguese label because the French text is a similar width.
    originals=[119,629,555,706,897,896]
    mapping={id:max(idx)+1+j for j,id in enumerate(originals)}
    new={}
    for id in originals:
        b=idx[id][1]
        for a,v in mapping.items(): b=b.replace(ref(a),ref(v))
        if id==119: b=b.replace(label('Português '),label('French'))
        if id==706: b=b.replace(label('Português'),label('Français'))
        if id==896:
            assert b[-4:]==u32(2)
            b=b[:-4]+u32(10)
        new[mapping[id]]=b
    assert ref(mapping[896]) in new[mapping[897]] and ref(mapping[706]) in new[mapping[897]]
    bar=idx[633][1]
    assert bar[52:56]==u32(9)
    modified={633:bar[:52]+u32(10)+bar[56:164]+ref(mapping[629])+bar[164:]}
    # Keep the version label clear. Preserve the baseline and aspect of every language.
    positions={636:-817,612:-641,629:-452,596:-452,634:-256,602:-72,627:102,640:263,605:408,mapping[629]:576}
    boxes=[]
    for id,x in positions.items():
        b=bytearray(new[id] if id in new else idx[id][1])
        sx,sy=struct.unpack_from('<ff',b,40)
        sx*=.89; sy*=.89
        struct.pack_into('<ff',b,40,sx,sy)
        struct.pack_into('<ff',b,len(b)-24,x,-492 if id!=596 else -492-29.5*.89)
        width=sx*struct.unpack_from('<f',b,len(b)-16)[0]
        if id!=596: boxes.append((x-width/2,x+width/2))
        (new if id in new else modified)[id]=bytes(b)
    assert all(a[1]<b[0] for a,b in zip(boxes,boxes[1:])),boxes
    # Keep original object bytes for unmodified records. New records share the original type table.
    records=bytearray()
    data=bytearray()
    def emit(id,b,typeid):
        data.extend(bytes(-len(data)%8))
        records.extend(struct.pack('<qqIi',id,len(data),len(b),typeid))
        data.extend(b)
    for id,c,o,n,i in rows:
        emit(id,modified.get(id,idx[id][1]),struct.unpack_from('<i',src,i+20)[0])
    for old,id in mapping.items():
        emit(id,new[id],struct.unpack_from('<i',src,idx[old][2]+20)[0])
    out=bytearray(src[:pos-6])+u32(len(rows)+len(new))+bytes(2)+records+src[rows[-1][-1]+24:48+meta]
    new_meta=len(out)-48
    out.extend(bytes(-len(out)%16))
    new_base=len(out)
    out.extend(data)
    struct.pack_into('>IQQ',out,20,new_meta,len(out),new_base)
    check={i:out[o:o+n] for i,c,o,n,_ in obj(out)}
    assert len(check)==len(idx)+len(new)
    for id in idx: assert check[id]==modified.get(id,idx[id][1])
    for id in new: assert check[id]==new[id]
    assert string(check[mapping[706]],88)[0]=='Français'
    assert ref(mapping[629]) in check[633]
    return out
if __name__=='__main__':
    (P/'out').mkdir(exist_ok=True)
    from hashlib import sha256
    backup=D.parent/'NJC-FR-originaux/level0'
    src=(backup if backup.is_file() else D/'level0').read_bytes()
    if sha256(src).hexdigest()!='ce57cf98d7b162d4ce112bbce34666f759e9fc22d0293f562c98d313cc8fc321':
        raise ValueError('Scène de titre incompatible avec la version 1.C')
    (P/'out/level0').write_bytes(create(src))


