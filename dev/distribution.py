"""Paquet de référence sans interpréteur. La VF ne contient que les deltas et les ajouts."""
import io
from pathlib import Path
import zipfile

DEV = Path(__file__).resolve().parent
VERSION = '1.0'
PREFIX = 'Patch-FR/'
def packed(files, compression=zipfile.ZIP_DEFLATED):
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, 'w') as archive:
        for name, value in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            exe = name.endswith(('Traduction-FR.sh','/bin/python3.13'))
            info.external_attr = (0o100755 if exe else 0o100644) << 16
            archive.writestr(info, value, compress_type=compression)
    return raw.getvalue()



def program():
    return {'Traduction-FR.py':(DEV/'installer/Traduction-FR.py').read_bytes(),
            'patch/versions.txt':(DEV/'installer/versions.txt').read_bytes(),
            'Lisez-moi.txt':(DEV/'Notice.txt').read_bytes(),
            'LICENSE.txt':(DEV.parent/'LICENSE').read_bytes()}


def extract(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if archive.testzip() or len(set(archive.namelist()))!=len(archive.namelist()):
            raise ValueError('ZIP incorrect')
        pkg = {name.removeprefix(PREFIX):archive.read(name) for name in archive.namelist()}
    for name in program():
        pkg.pop(name)
    return {k.removeprefix('patch/'):v for k,v in pkg.items()}


def make(files):
    package=program()
    package.update({'patch/'+name:data for name,data in files.items()})
    return packed({PREFIX+k:v for k,v in package.items()})
