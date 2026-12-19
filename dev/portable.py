"""Assemble les deux versions portables avec les interpréteurs amont vérifiés."""
import hashlib
import io
from pathlib import Path
import tarfile
import urllib.request
import zipfile

from distribution import DEV, PREFIX, VERSION, packed

ROOT=DEV.parent
OUTPUT=ROOT/'Sorties'
CACHE=OUTPUT/'cache'
SOURCES={
    'Windows':('https://www.python.org/ftp/python/3.15.3/python-3.15.3-amd64.zip',
               'dbc2e800084e725942726e67cc8d9e65574b3c8287f3f09bb89429a8ac284307'),
    'Linux':('https://github.com/astral-sh/python-build-standalone/releases/download/20261215/'
             'cpython-3.13.18%2B20261215-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz',
             'ff74eb4cbfedf13968cb04545b4626bbcd1c05bf976f7dbaa625cb5143ef44b7')
}
WIN = b'@echo off\r\nstart "" "%~dp0runtime\\pythonw.exe" -I -S -B "%~dp0Traduction-FR.py"\r\n'
LINUX = b'''#!/bin/sh
set -eu
cd -P "$(dirname "$0")"
export TCL_LIBRARY="$PWD/runtime/lib/tcl9.0"
export TK_LIBRARY="$PWD/runtime/lib/tk9.0"
py="$PWD/runtime/bin/python3.13"
if [ ! -x "$py" ]; then chmod u+x "$py"; fi
exec "$py" -I -S -B "$PWD/Traduction-FR.py" "$@"
'''


def source(osname):
    url,digest=SOURCES[osname]
    local=CACHE/url.rsplit('/',1)[1]
    if local.is_file():
        blob=local.read_bytes()
    else:
        with urllib.request.urlopen(url,timeout=120) as r:
            blob=r.read()
    if hashlib.sha256(blob).hexdigest()!=digest:
        raise ValueError('Distribution Python inattendue pour '+osname)
    if not local.exists():
        local.parent.mkdir(exist_ok=True,parents=True)
        local.write_bytes(blob)
    return blob


def keep_std(name):
    if not name.endswith('.py'):
        return False
    if '/' not in name:
        return name[:-3] in set("""
        __future__ _abc _colorize _collections_abc _compat_pickle _compression
        _opcode_metadata _py_abc _py_warnings _pyio _sitebuiltins _strptime
        _threading_local _weakrefset abc argparse ast base64 bisect bz2 calendar
        codecs codeop contextlib copy copyreg dataclasses datetime difflib dis
        enum errno fnmatch functools genericpath gettext glob gzip hashlib heapq
        inspect io ipaddress keyword linecache locale lzma ntpath numbers opcode
        operator os pickle pickletools platform posixpath pprint queue quopri
        random reprlib runpy selectors shutil signal site stat string stringprep
        struct subprocess sysconfig tempfile textwrap threading timeit token
        tokenize traceback types typing unicodedata warnings weakref zipimport
        _sysconfigdata__linux_x86_64-linux-gnu _pyrepl _pylong _pydecimal
        annotationlib _contextvars _ios_support _osx_support _aix_support
        _py_repl _sre _struct _markupbase fractions
        _weakref _tokenize _ast_unparse
        """.split()) or name.startswith('_sysconfigdata')
    module=name.split('/')[0]
    if module=='tkinter':
        return name.split('/')[-1] in ('__init__.py','constants.py','commondialog.py',
                                       'messagebox.py','filedialog.py','dialog.py','ttk.py','simpledialog.py')
    return module in {'collections','re','encodings','json','pathlib','compression','importlib',
                      'concurrent','logging','urllib','zipfile','html'}


def windows(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        for name in archive.namelist():
            if (name in {'python.exe','pythonw.exe','python315.dll','python3.dll','vcruntime140.dll',
                         'vcruntime140_1.dll','LICENSE.txt','DLLs/_tkinter.pyd','DLLs/tcl90.dll',
                         'DLLs/_ctypes.pyd','DLLs/libffi-8.dll','Lib/ctypes/__init__.py',
                         'Lib/ctypes/_layout.py','Lib/ctypes/_endian.py','Lib/ctypes/wintypes.py',
                         'DLLs/tcl9tk90.dll','DLLs/zlib1.dll','DLLs/libtommath.dll','DLLs/select.pyd',
                         'DLLs/_queue.pyd','DLLs/unicodedata.pyd','DLLs/_bz2.pyd','DLLs/_lzma.pyd'}
                    or (name.startswith('Lib/') and keep_std(name[4:]))):
                yield name,archive.read(name)
    yield 'python315._pth',b'.\r\nLib\r\nDLLs\r\n'


def linux(blob):
    dyn=set("""_bisect _blake2 _bz2 _codecs_cn _codecs_hk _codecs_iso2022 _codecs_jp _codecs_kr
               _codecs_tw _contextvars _datetime _heapq _json _lzma _md5 _multibytecodec _opcode
               _posixsubprocess _queue _random _sha1 _sha2 _sha3 _struct _tkinter binascii fcntl
               grp math select unicodedata zlib _typing _pickle array termios""".split())
    with tarfile.open(fileobj=io.BytesIO(blob),mode='r:gz') as archive:
        for entry in archive:
            if not entry.isfile():
                continue
            name=entry.name.removeprefix('python/')
            if name.startswith('lib/python3.13/'):
                part=name.removeprefix('lib/python3.13/')
                if part.startswith('lib-dynload/'):
                    if part.split('/')[-1].split('.')[0] not in dyn:
                        continue
                elif not keep_std(part) and part!='LICENSE.txt':
                    continue
            elif name.startswith(('lib/tk9.0/','lib/tcl9.0/')):
                if '/demos/' in name:
                    continue
            elif name not in {'bin/python3.13','lib/libtcl9tk9.0.so','lib/libtcl9.0.so'}:
                continue
            yield name,archive.extractfile(entry).read()


def filename(osname):
    return f'Neo-Junk-City-FR-{VERSION}-{osname}-x64.zip'


def assemble(osname,base):
    win=osname=='Windows'
    files=dict(base)
    files[PREFIX+('Traduction-FR.cmd' if win else 'Traduction-FR.sh')]=WIN if win else LINUX
    for name,value in (windows if win else linux)(source(osname)):
        if '..' in name or name.startswith(('/', '\\')) or ':' in name or '\\' in name:
            raise ValueError(name)
        files[PREFIX+'runtime/'+name]=value
    for p in (DEV/'licences').glob('*.txt'):
        if win and p.name not in {'LICENSE.tcl.txt','LICENSE.tk.txt','LICENSE.tommath.txt',
            'LICENSE.zlib.txt','LICENSE.zlib-ng.txt','LICENSE.bzip2.txt','LICENSE.liblzma.txt',
            'LICENSE.mpdecimal.txt','NOTICE-Windows.txt'}:
            continue
        if not win and 'Windows' in p.name:
            continue
        files[PREFIX+'licences/'+p.name]=p.read_bytes()
    files[PREFIX+'licences/Provenance.txt']=('\n'.join(SOURCES[osname])+'\n').encode()
    return packed(files)


def build():
    with zipfile.ZipFile(ROOT/'Neo-Junk-City-FR.zip') as archive:
        base={n:archive.read(n) for n in archive.namelist()}
    OUTPUT.mkdir(exist_ok=True)
    for system in SOURCES:
        data=assemble(system,base)
        path=OUTPUT/filename(system)
        path.write_bytes(data)
        print(path.name,len(data),hashlib.sha256(data).hexdigest(),flush=True)


if __name__=='__main__':
    build()
