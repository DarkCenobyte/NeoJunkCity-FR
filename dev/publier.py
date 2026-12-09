"""Vérifier le ZIP du dépôt et publier une copie numérotée sur GitHub."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REPO = 'DarkCenobyte/NeoJunkCity-FR'
WEB = 'https://github.com/' + REPO
API = 'https://api.github.com/repos/' + REPO
FIXED = 'Neo-Junk-City-FR.zip'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def archive(tag, data, expected):
    check(re.fullmatch(r'v\d+\.\d+\.\d+(?:-(?:alpha|beta|rc)(?:\.\d+)?)?', tag),
          'Tag inattendu, par exemple v0.8.10-alpha')
    version = tag[1:].replace('-', ' ')
    name = f'Neo-Junk-City-FR-{tag[1:]}.zip'
    digest = hashlib.sha256(data).hexdigest()
    check(digest == expected, 'Le SHA-256 du ZIP diffère de celui de dev/atelier.py.')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        manifest = json.loads(z.read('Patch-FR/manifest.json'))
        files = ['Installer.cmd', 'Desinstaller.cmd', 'patch.ps1', 'Notice.txt', 'manifest.json']
        files += [row['delta'] for row in manifest]
        check(all(re.fullmatch(r'[\w.-]+\.njc', row['delta']) for row in manifest), 'Delta invalide')
        check(sorted(z.namelist()) == sorted('Patch-FR/' + n for n in files)
              and len(set(files)) == len(files) and z.testzip() is None, 'Contenu du ZIP inattendu')
        notice = z.read('Patch-FR/Notice.txt').decode('utf-8-sig').replace('\r\n', '\n')
        check(notice.splitlines()[1].split('/')[0].strip() == 'Patch ' + version,
              'La version de la notice ne correspond pas au tag.')
        summary = ' '.join(notice.split('\n\n')[1].split())
    return name, digest, summary


def request(token, method, path, payload=None):
    host = 'https://uploads.github.com/repos/' + REPO if isinstance(payload, bytes) else API
    headers = {'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json'}
    if isinstance(payload, bytes):
        headers['Content-Type'] = 'application/zip'
    elif payload is not None:
        headers['Content-Type'] = 'application/json'
        payload = json.dumps(payload).encode()
    req = urllib.request.Request(host + path, data=payload, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.load(response)


def verify_download(url, data):
    # GitHub can take a moment to serve a newly published asset.
    for delay in (0, 2, 4, 8, 16):
        time.sleep(delay)
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                check(response.read() == data, 'Le téléchargement public diffère du ZIP validé.')
            return
        except urllib.error.HTTPError as error:
            if error.code not in (404, 502, 503, 504) or delay == 16:
                raise


def publish(token, tag, data, expected, summary=None):
    name, digest, default = archive(tag, data, expected)
    version = tag[1:].replace('-', ' ')
    pre = '-' in tag
    url = f'{WEB}/releases/download/{tag}/{name}'
    body = (f'{summary or default}\n\n'
            f'**[Télécharger le patch {version}]({url})** · Windows, édition Steam 1.b\n\n'
            'Fermez le jeu. Si une ancienne version est installée, utilisez son propre '
            '`Desinstaller.cmd` avant la mise à jour. Extrayez le ZIP du patch à côté de '
            '`Neo Junk City.exe`, puis lancez `Patch-FR/Installer.cmd`. '
            'Choisissez **Français** sur l’écran titre.\n\n'
            f'Les archives « Source code » contiennent les outils du projet. '
            f'[Guide d’installation]({WEB}#installation)\n\nSHA-256 du patch\n\n`{digest}`')
    title = 'Neo Junk City FR ' + version
    def api(method, path, value=None):
        return request(token, method, path, value)
    # Require an existing tag. Never manufacture a tag on the default branch.
    api('GET', '/git/ref/tags/' + tag)
    found = [r for r in api('GET', '/releases?per_page=100') if r['tag_name'] == tag]
    check(len(found) <= 1, 'Plusieurs publications correspondent au tag.')
    release = found[0] if found else api('POST', '/releases', dict(
        tag_name=tag, name=title, body=body, draft=True, prerelease=pre))
    path = '/releases/' + str(release['id'])
    check(release['prerelease'] == pre, 'Statut de publication inattendu.')
    if release['draft']:
        check(release['name'] == title and release['body'].replace('\r\n', '\n') == body,
              'Un autre brouillon existe déjà pour ce tag.')
    assets = release['assets']
    if not assets and release['draft']:
        assets = [api('POST', path + '/assets?name=' + name, data)]
    check(len(assets) == 1 and assets[0]['name'] == name and assets[0]['state'] == 'uploaded'
          and assets[0]['size'] == len(data) and assets[0].get('digest') == 'sha256:' + digest,
          'Pièce jointe absente ou différente. Aucun fichier existant ne sera remplacé.')
    if release['draft']:
        release = api('PATCH', path, dict(draft=False, prerelease=pre, make_latest='false' if pre else 'true'))
    check(not release['draft'] and release['prerelease'] == pre, 'Publication incomplète.')
    verify_download(url, data)
    print(tag, digest, release['html_url'], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tag')
    parser.add_argument('--publier', action='store_true', help='Publier avec GITHUB_TOKEN')
    args = parser.parse_args()
    data = (ROOT / FIXED).read_bytes()
    source = (ROOT / 'dev/atelier.py').read_text(encoding='utf8')
    expected, = re.findall(r"^SHA = '([0-9a-f]{64})'$", source, re.M)
    name, digest, summary = archive(args.tag, data, expected)
    link = f'{WEB}/releases/download/{args.tag}/{name}'
    check(link in (ROOT / 'README.md').read_text(encoding='utf8'), 'Actualisez le lien du README.')
    print(name, digest, summary, sep='\n')
    if args.publier:
        publish(os.environ['GITHUB_TOKEN'], args.tag, data, expected)


if __name__ == '__main__':
    main()
