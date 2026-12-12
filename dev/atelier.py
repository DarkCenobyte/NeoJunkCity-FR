"""Préparer une copie de travail locale et reconstruire le patch français."""
import argparse
import gzip
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import zipfile

import build as b
from speech import obj, read

DEV = Path(__file__).resolve().parent
ROOT = DEV.parent
ZIP = ROOT / 'Neo-Junk-City-FR.zip'
SHA = '56394b95202145afd466b5474776e493b0c78afb3d4d0e0c81846a4dad33ff28'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), 'Clé JSON en double')
    return result


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode()


def local(path, data):
    if path.exists():
        check(path.read_bytes() == data, f'Fichier modifié conservé. Vérifiez {path}')
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(data)


def expand(data, source):
    stream = io.BytesIO(gzip.decompress(data))
    check(stream.read(4) == b'NJC1', 'Delta invalide')
    num = lambda: struct.unpack('<I',stream.read(4))[0]
    result = bytearray()
    while True:
        op = stream.read(1)
        if op == b'E':
            check(not stream.read(), 'Delta invalide')
            return bytes(result)
        if op == b'C':
            off,n = num(),num()
            part = source[off:off+n]
        elif op == b'L':
            n = num()
            part = stream.read(n)
        else:
            raise ValueError('Opération inconnue')
        check(len(part)==n, 'Delta invalide')
        result.extend(part)


def catalogue(data):
    offset, size = next((o, n) for i, _, o, n, _ in obj(data) if i == 14062)
    rows = list(read(data[offset:offset + size]))
    check(len(rows) == len({r['id'] for r in rows}) == 13455, 'Catalogue inattendu')
    return rows


def sources():
    check(b.digest(ZIP.read_bytes()) == SHA, 'ZIP de référence différent de la version 0.8.22 alpha')
    with zipfile.ZipFile(ZIP) as z:
        entries = json.loads(z.read('Patch-FR/manifest.json'))
        for item in entries:
            name = item['path']
            raw = b.original(name) if item['before'] else b''
            check(not item['before'] or b.digest(raw) == item['before'],
                  'Original Steam 1.b différent pour ' + name)
            data = expand(z.read('Patch-FR/' + item['delta']), raw)
            check(b.digest(data) == item['after'], 'Échec de reconstruction de ' + name)
            yield name, raw, data


def prepare():
    files = {}
    for name, raw, data in sources():
        if name == 'resources.assets':
            rows = catalogue(data)
            # Uniquement sur le poste du joueur. Ne jamais versionner cette extraction.
            files['catalogue-local.json'] = encode([
                dict(id=r['id'], scene=r['scene'], personnage=r['who'],
                     anglais=r['en'], francais=r['langs'][-1]) for r in rows])
        elif name in ('sharedassets0.assets','resources.assets.resS'):
            continue  # Les modules de police reconstruisent ces fichiers depuis les originaux.
        elif name == 'StreamingAssets/FrenchCredits.png':
            files['art/FrenchCredits.png'] = data
        elif name.startswith('StreamingAssets/'):
            files['mail/' + Path(name).name] = data
        else:
            files['runtime/out/' + name] = data
    journal = json.loads(files['mail/French.json'])['entries']
    lines = ['|'.join((x['key'], x['name'], x['description'].replace('\n', r'\n'))) for x in journal]
    files['mail/journal.fr'] = ('\n'.join(lines) + '\n').encode()
    base = expand((DEV / 'base.njc').read_bytes(), b.original('Managed/Assembly-CSharp.dll'))
    check(b.digest(base) == '2e053226785a373caa05dbf197af89be8ebb5f5b7e14a4e37bad0cb8b443d0b4',
          'Base du module incorrecte')
    files['credits/base.dll'] = base
    for name, data in files.items():
        local(DEV / name, data)
    from credits import extract
    extract.main()
    if not (ROOT / 'corrections.json').exists():
        local(ROOT / 'corrections.json', encode({}))
    print('Préparation terminée. Consultez dev/catalogue-local.json et éditez corrections.json.')


def build():
    check((DEV / 'catalogue-local.json').exists(), 'Lancez d’abord la commande preparer.')
    for name, raw, data in sources():
        if name == 'resources.assets':
            rows = catalogue(raw)
            translated = catalogue(data)
    by_id = {str(r['id']): r['j'] for r in rows}
    texts = {r['j']: r['langs'][-1] for r in translated}
    edits = json.loads((ROOT / 'corrections.json').read_text(encoding='utf-8-sig'), object_pairs_hook=unique)
    check(isinstance(edits, dict), 'Objet JSON attendu dans corrections.json')
    for key, value in edits.items():
        check(key in by_id and isinstance(value, str), 'Numéro ou texte invalide pour ' + key)
        j = by_id[key]
        old = texts[j]
        value = b.typography(value.strip())
        check(value and '\0' not in value and b.tags(value) == b.tags(old),
              'Texte vide, caractère nul ou balises différentes au numéro ' + key)
        texts[j] = old[:len(old)-len(old.lstrip())] + value + old[len(old.rstrip()):]
    dest = ROOT / 'Sorties'
    dest.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        folder = Path(tmp) / 'Patch-FR'
        b.package(texts, folder, rows)
        files = {'Patch-FR/' + f.name: f.read_bytes() for f in folder.iterdir()}
        with zipfile.ZipFile(ZIP) as z:
            same = set(files) == set(z.namelist()) and all(z.read(n) == content for n, content in files.items())
        if same:
            check(not edits or all(texts[r['j']] == r['langs'][-1] for r in translated),
                  'La correction n’a pas été appliquée')
            print('Tous les fichiers reconstruits sont identiques à la distribution.')
        else:
            print('Version personnalisée. Vérifiez les changements avant de la partager.')
        archive = Path(tmp) / 'patch.zip'
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
            for name in sorted(files):
                z.writestr(name, files[name])
        with zipfile.ZipFile(archive) as z:
            check(z.testzip() is None, 'ZIP invalide')
        key = b.digest(files['Patch-FR/manifest.json'])[:12]
        output = dest / ('Neo-Junk-City-FR-local-' + key + '.zip')
        os.replace(archive, output)
        print(output)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Relancez Python sans -O pour conserver les contrôles.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['preparer', 'construire'])
    try:
        (prepare if parser.parse_args().action == 'preparer' else build)()
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        sys.exit(str(exc))

