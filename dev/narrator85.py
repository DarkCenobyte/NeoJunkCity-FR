"""Private narrator alternates in the original Sixtyfour Touching font (Steam 1.b)."""
import hashlib
import unicodedata
from struct import pack, pack_into, unpack_from, iter_unpack
from font84 import pad, checksum, u16, readmap

FONT_ID = 2424
LETTERS = 'ÀÂÄÇÉÈÊËÎÏÔÖÙÛÜàâäçéèêëîïôöùûüÿ'
SOURCE = '30ae99a4c48b2f812b7489740bf8586b64e543480300e23ee8fa2f810b65a51a'

class FontData(bytes):
    """Use copy instructions for matching spans of the original font."""

def add_codes(cm, additions):
    # Both Unicode records share a single format 4 subtable. Insert new
    # segments before the sentinel. Keep the original glyph array verbatim.
    assert cm[:20] == bytes.fromhex('0000000200000003000000140003000100000014')
    old = readmap(cm[20:])
    keys = sorted(additions)
    assert max(old) < min(keys) <= max(keys) < 0xffff
    n, k = u16(cm,26)//2, len(keys)
    total = n+k
    power = total.bit_length()-1
    out = bytearray(cm[:20])
    out.extend(pack('>7H',4,len(cm)-20+8*k,0,total*2,2<<power,power,2*total-(2<<power)))
    pos = 34
    for field in range(4):
        values = list(unpack_from('>'+str(n)+'H',cm,pos))
        pos += 2*n
        if field < 2:
            insert = keys
        elif field == 2:
            insert = [(additions[c]-c)&65535 for c in keys]
        else:
            assert values[-1] == 0
            values = [v+2*k if v else 0 for v in values]
            insert = [0]*k
        values[-1:-1] = insert
        out.extend(pack('>'+str(total)+'H',*values))
        if field == 0:
            out.extend(cm[pos:pos+2])
            pos += 2
    out.extend(cm[pos:])
    assert readmap(out[20:]) == {**old,**additions}
    return out

def extend(src):
    if hashlib.sha256(src).hexdigest()!=SOURCE:
        raise ValueError('Police de narration incompatible avec la version 1.b')
    records=list(iter_unpack('>4sIII',src[12:12+16*u16(src,4)]))
    t={tag:bytearray(src[p:p+n]) for tag,_,p,n in records}
    mapping=readmap(t[b'cmap'][20:])
    count=u16(t[b'maxp'],4)
    loc=[2*x for x, in iter_unpack('>H',t[b'loca'])]
    glyf=t[b'glyf']
    assert u16(t[b'head'],50)==0 and len(loc)==count+1 and loc[-1]==len(glyf)
    # All glyphs from index 2 on share the last full horizontal advance.
    assert u16(t[b'hhea'],34)==3 and u16(t[b'hmtx'],8)==1024
    post=t[b'post']
    assert post[:4]==bytes.fromhex('00020000') and u16(post,32)==count
    index_end=34+2*count
    name_id=max(unpack_from('>'+str(count)+'H',post,34))+1
    names=bytearray()
    indices=bytearray()
    additions={}
    low,high=unpack_from('>hhh',t[b'head'],38)[::2]
    def components(char):
        i=mapping[ord(char)]
        g=glyf[loc[i]:loc[i+1]]
        assert unpack_from('>h',g)[0]==-1 and (len(g)-10)%8==0
        parts=[]
        for flags,k,x,y in iter_unpack('>HHhh',g[10:]):
            assert flags in (0x27,0x07)
            parts.append((k,x,y))
        return parts
    def bounds(parts):
        boxes=[]
        for k,x,y in parts:
            left,bottom,right,top=unpack_from('>4h',glyf,loc[k]+2)
            boxes.append((left+x,bottom+y,right+x,top+y))
        return tuple(op(axis) for op,axis in zip((min,min,max,max),zip(*boxes)))
    for letter in LETTERS:
        code=0xe000+ord(letter)
        gid=mapping[ord(letter)]
        assert gid>=2 and code not in mapping
        # Copy the normal letter in full, including its original crossbars
        # and terminals. The accent replaces the dot on lowercase i.
        base,mark=unicodedata.normalize('NFD',letter)
        body=components('ı' if base=='i' else base)
        if mark=='\u0327':
            # Keep the game's two-step cedilla attached BELOW the intact C.
            accent=[(k,x,y-128) for k,x,y in components(letter) if y<=0]
            assert len(accent)==2 and bounds(accent)[3]==2
        else:
            # Lowercase versions isolate the marks cleanly in the top rows.
            # One empty grid row gives 124 units of clear space because each
            # 128-unit pixel extends two units beyond each vertical edge.
            accent=[p for p in components(letter.lower()) if p[2]>=640]
            shift=bounds(body)[3]+124-bounds(accent)[1]
            assert shift%128==0
            accent=[(k,x,y+shift) for k,x,y in accent]
            assert bounds(accent)[1]-bounds(body)[3]==124
        parts=body+accent
        assert len(parts)<=u16(t[b'maxp'],28)
        box=bounds(parts)
        low,high=min(low,box[1]),max(high,box[3])
        g=bytearray(pack('>5h',-1,*box))
        for i,part in enumerate(parts):
            g.extend(pack('>HHhh',0x27 if i+1<len(parts) else 0x07,*part))
        additions[code]=len(loc)-1
        glyf.extend(g)
        loc.append(len(glyf))
        t[b'loca'].extend(pack('>H',len(glyf)//2))
        t[b'hmtx'].extend(pack('>h',box[0]))
        name=('uni%04X'%code).encode('ascii')
        indices.extend(pack('>H',name_id))
        names.extend(bytes([len(name)])+name)
        name_id+=1
    total=len(loc)-1
    post[index_end:index_end]=indices
    post.extend(names)
    pack_into('>H',post,32,total)
    pack_into('>H',t[b'maxp'],4,total)
    t[b'cmap']=add_codes(t[b'cmap'],additions)
    pack_into('>H',t[b'OS/2'],66,max(additions))
    assert (low,high)==(-258,1282)
    pack_into('>HH',t[b'OS/2'],74,high,-low)
    pack_into('>h',t[b'head'],38,low)
    pack_into('>h',t[b'head'],42,high)
    pack_into('>I',t[b'head'],8,0)
    # Preserve the original ascender, descender, leading and every standard
    # character mapping. Only the French narrator requests the new indices.
    out=bytearray(src[:12+16*len(t)])
    offsets={}
    for tag,_,_,_ in sorted(records,key=lambda row:row[2]):
        offsets[tag]=len(out)
        out.extend(pad(t[tag]))
    for i,tag in enumerate(t):
        pack_into('>4sIII',out,12+i*16,tag,checksum(t[tag]),offsets[tag],len(t[tag]))
    pack_into('>I',out,offsets[b'head']+8,(0xb1b0afba-checksum(out))&0xffffffff)
    assert checksum(out)==0xb1b0afba
    return FontData(out)

def edits(src,rows,changes):
    _,kind,start,size,index=next(r for r in rows if r[0]==FONT_ID)
    assert kind==128
    pos=start+100
    n=unpack_from('<I',src,pos-4)[0]
    new=extend(src[pos:pos+n])
    growth=len(new)-n
    assert growth%4==0
    changes.extend([(index+16,4,pack('<I',size+growth)),
                    (pos-4,4,pack('<I',len(new))),(pos,n,new),
                    (start+size,(-size)%8,bytes((-(size+growth))%8))])
    return start,growth+(-(size+growth))%8-(-size)%8

def verify(before,after):
    a=unpack_from('<I',before,96)[0]
    b=unpack_from('<I',after,96)[0]
    assert before[:96]==after[:96] and before[100+a:]==after[100+b:]
    assert after[100:100+b]==extend(before[100:100+a])
