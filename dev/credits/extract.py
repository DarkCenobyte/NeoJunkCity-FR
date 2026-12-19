"""Recover editable scene entries and graphics from the local 1.0 module.

Read the PE metadata without loading or executing the game. This decoder is
specific to the release module produced by build.ps1, not a general IL reader.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNTIME = HERE.parent / 'runtime'
sys.path.insert(0, str(RUNTIME))
from compact import Image, rd

def check(ok, message):
    if not ok:
        raise ValueError(message)

def decode():
    img = Image(RUNTIME / 'out/Managed/NJCFrenchCredits.dll')
    data = img.b
    check(hashlib.sha256(data).hexdigest() ==
          '1f8dc8e694f5859e66acef9057dbe9e93421f4a62efcb3d240fbfc1606863f9e',
          'Le module attendu est celui du patch 1.0 non modifié.')
    def stream(name):
        return img.meta + rd(data, img.meta + img.streams[name])
    def string(token):
        check(token >> 24 == 0x70, 'Jeton de chaîne invalide')
        pos = stream('#US') + (token & 0xffffff)
        n = 1 if data[pos] < 128 else 2 if data[pos] < 192 else 4
        length = int.from_bytes(data[pos:pos+n], 'big') & {1:127,2:16383,4:0x1fffffff}[n]
        return data[pos+n:pos+n+length-1].decode('utf-16-le')
    # Each dictionary entry uses ldsfld, ldstr, ldstr, callvirt.
    # The first string in each pair is a hash, never the source text.
    load_words = 20
    pos = stream('#Strings') + rd(data, img.row(load_words)+8, 'H')
    check(data[pos:pos+10] == b'LoadWords\0', 'Méthode de traduction absente')
    body, header, _ = img.body(load_words)
    code = body[header:]
    check(code[-1] == 0x2a and len(code) == 130*20+1, 'Code inattendu')
    modes = {14:'ui', 15:'speech', 16:'label', 17:'notification', 18:'chat', 19:'word'}
    entries = []
    for pos in range(0, len(code)-1, 20):
        check(code[pos:pos+20:5] == bytes([0x7e,0x72,0x72,0x6f]), 'Instruction inattendue')
        mode = modes.get(rd(code, pos+1) - 0x04000000)
        check(mode is not None, 'Table de traduction inconnue')
        entries.append(dict(mode=mode, sha256=string(rd(code,pos+6)), fr=string(rd(code,pos+11))))
    # NJC.Pixels is the only embedded managed resource. The CLI directory
    # contains its byte length followed by the data and alignment padding.
    pos = img.off(rd(data, img.cli+24))
    size = rd(data, pos)
    check(4+size <= rd(data, img.cli+28) and rd(data,pos+4)==1, 'Ressource graphique invalide')
    return {'scene.json':(json.dumps(entries,ensure_ascii=False,indent=2)+'\n').encode(),
            'Pixels.bin':bytes(data[pos+4:pos+4+size])}

def main():
    files = decode()
    for name, data in files.items():
        path = HERE / name
        check(not path.exists() or path.read_bytes()==data, f'Fichier modifié conservé : {path}')
    for name, data in files.items():
        path = HERE / name
        if not path.exists():
            with path.open('xb') as f:
                f.write(data)
        print(path)

if __name__=='__main__':
    main()
