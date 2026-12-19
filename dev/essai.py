"""Smoke test of the actual portable launcher in a temporary synthetic game."""
import gzip
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zipfile

from portable import OUTPUT, filename


def smoke():
    target='Windows' if sys.platform=='win32' else 'Linux'
    path=OUTPUT/filename(target)
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)/'Jeu de test'
        data=root/'Neo Junk City_Data'
        data.mkdir(parents=True)
        (root/'Neo Junk City.exe').touch()
        with zipfile.ZipFile(path) as archive:
            archive.extractall(root)
        pkg=root/'Patch-FR'
        if target=='Linux':
            command=['sh',str(pkg/'Traduction-FR.sh')]
            subprocess.run(['xvfb-run','-a',*command,'--test-interface'],check=True,timeout=45)
        else:
            command=[str(pkg/'runtime/python.exe'),'-I','-S','-B',str(pkg/'Traduction-FR.py')]
            subprocess.run([*command,'--test-interface'],check=True,timeout=45)
        manifest=pkg/'patch/manifest.json'
        entries=json.loads(manifest.read_bytes())
        for i,e in enumerate(entries):
            p=data/e['path']
            p.parent.mkdir(parents=True,exist_ok=True)
            original=bytes(range(100+i)) if e['before'] else b''
            recipe=b'NJC1'
            if original:
                p.write_bytes(original)
                e['before']=hashlib.sha256(original).hexdigest()
                recipe+=b'C'+struct.pack('<II',0,len(original))
            suffix=b'FR'
            recipe+=b'L'+struct.pack('<I',len(suffix))+suffix+b'E'
            e['after']=hashlib.sha256(original+suffix).hexdigest()
            e['size']=len(original+suffix)
            (pkg/'patch'/e['delta']).write_bytes(gzip.compress(recipe))
        manifest.write_text(json.dumps(entries),encoding='ascii')
        for action in ('installer','verifier','desinstaller'):
            subprocess.run([*command,'--'+action,str(root)],check=True,timeout=45)
            for e in entries:
                p=data/e['path']
                observed=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
                if observed!=e['before' if action=='desinstaller' else 'after']:
                    raise ValueError(e['path'])
        if (root/'NJC-FR-originaux').exists():
            raise ValueError('Restes de la sauvegarde temporaire')
        print('OK',target,'interface, détection, installation, vérification, désinstallation.')


if __name__=='__main__':
    smoke()
