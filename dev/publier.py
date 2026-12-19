"""Vérifier la base commune, tester le lanceur et publier les deux ZIP."""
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

from distribution import PREFIX, VERSION, program, extract
from portable import OUTPUT, SOURCES, build, filename
from essai import smoke

ROOT = Path(__file__).resolve().parents[1]
REPO = 'DarkCenobyte/NeoJunkCity-FR'
WEB = 'https://github.com/' + REPO
API = 'https://api.github.com/repos/' + REPO
FIXED = 'Neo-Junk-City-FR.zip'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def artifacts(tag):
    check(re.fullmatch(r'v\d+\.\d+(?:\.\d+)?',tag) and tag=='v'+VERSION,'Tag et version incompatibles')
    data=(ROOT/FIXED).read_bytes()
    source=(ROOT/'dev/atelier.py').read_text('utf8')
    expected, = re.findall(r"^SHA = '([0-9a-f]{64})'$",source,re.M)
    check(hashlib.sha256(data).hexdigest()==expected,'ZIP de référence incorrect')
    deltas=extract(data)
    expected_files={e['delta'] for e in json.loads(deltas['manifest.json'])}|{'manifest.json'}
    check(set(deltas)==expected_files and len(deltas)==10,'Manifeste incorrect')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        base={n:archive.read(n) for n in archive.namelist()}
    check(base=={PREFIX+k:v for k,v in program().items()} |
          {PREFIX+'patch/'+k:v for k,v in deltas.items()},'Sources différentes du ZIP de référence')
    readme=(ROOT/'README.md').read_text('utf8')
    started=int(time.time())
    build()
    results={}
    for system in SOURCES:
        name=filename(system)
        url=WEB+'/releases/download/'+tag+'/'+name
        check(url in readme,'Lien du README absent pour '+system)
        blob=(OUTPUT/name).read_bytes()
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            check(not archive.testzip() and all(archive.read(k)==v for k,v in base.items()),'ZIP invalide')
            finished=int(time.time())
            for info in archive.infolist():
                n=info.filename
                check(info.extra[:5]==b'UT\x05\x00\x01' and
                      started <= int.from_bytes(info.extra[5:9],'little') <= finished,
                      'Heure de création incorrecte pour '+n)
                check(n.startswith(PREFIX) and '..' not in n and '\\' not in n,'Chemin incorrect')
            check(PREFIX+'licences/LICENSE.tk.txt' in archive.namelist(),'Licence manquante')
            check(PREFIX+'Traduction-FR.'+('cmd' if system=='Windows' else 'sh') in archive.namelist(),'Lanceur absent')
        digest=hashlib.sha256(blob).hexdigest()
        results[name]=(system,url,blob,digest)
    return results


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


def publish(token,tag,files):
    title='Neo Junk City FR '+tag
    links=' · '.join(f'**[{system} x64]({url})**' for system,url,_,_ in files.values())
    sums='\n'.join(f'{digest}  {name}' for name,(_,_,_,digest) in files.items())
    news=('**Installation après une vérification Steam**\n\n'
          'Si Steam a restauré le jeu, choisissez **Réinstaller** ou **Réparer**. '
          '**Désinstaller** retire les fichiers de la VF reconnus et préserve les originaux déjà restaurés. '
          'Les ZIP portent désormais leur date de création. La traduction est identique à la v1.0.\n\n'
          if tag=='v1.1' else '')
    if tag=='v1.1.1':
        news=('**Droits Windows dans les dossiers protégés**\n\n'
              'Lancez le programme normalement. Si Windows refuse l’écriture, le lanceur peut demander '
              'l’autorisation pour cette opération via Python. La détection et la vérification restent en lecture seule. '
              'Les correctifs Steam de la v1.1 sont inclus. Aucune réinstallation nécessaire si la VF fonctionne déjà.\n\n')
    body=(f'Traduction française non officielle pour **Steam v1.C · build 27463712**.\n\n{links}\n\n{news}'
          'Extrayez le ZIP correspondant à votre système, puis lancez `Traduction-FR.cmd` sous Windows '
          'ou `sh Traduction-FR.sh` sous Linux avec Proton. Python et ses licences sont inclus. '
          'Le même programme installe et désinstalle le patch. Choisissez **Français** sur l’écran titre.\n\n'
          'Les archives « Source code » sont destinées au développement.\n\n'
          f'Empreintes SHA-256\n\n```text\n{sums}\n```')
    def api(method,path,value=None):
        return request(token,method,path,value)
    ref=api('GET','/git/ref/tags/'+tag)
    check(ref['object']['sha']==os.environ['GITHUB_SHA'],'Tag déplacé')
    matches=[r for r in api('GET','/releases?per_page=100') if r['tag_name']==tag]
    check(len(matches)<=1,'Plusieurs publications')
    release=matches[0] if matches else api('POST','/releases',dict(
        tag_name=tag,name=title,body=body,draft=True,prerelease=False))
    path='/releases/'+str(release['id'])
    check(not release['prerelease'] and release['name']==title and
          release['body'].replace('\r\n','\n')==body,'Publication existante différente')
    assets={a['name']:a for a in release['assets']}
    check(set(assets)<=set(files),'Pièces jointes inattendues')
    for name,(_,_,blob,digest) in files.items():
        if name not in assets and release['draft']:
            assets[name]=api('POST',path+'/assets?name='+name,blob)
        item=assets[name]
        check(item['state']=='uploaded' and item['size']==len(blob)
              and item.get('digest')=='sha256:'+digest,'Pièce jointe incorrecte')
    if release['draft']:
        release=api('PATCH',path,dict(draft=False,prerelease=False,make_latest='true'))
    check(not release['draft'] and not release['prerelease'],'Publication incomplète')
    for _,url,blob,_ in files.values():
        verify_download(url,blob)
    print(tag,release['html_url'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tag')
    parser.add_argument('--publier',action='store_true')
    args=parser.parse_args()
    files=artifacts(args.tag)
    smoke()
    if args.publier:
        publish(os.environ['GITHUB_TOKEN'],args.tag,files)
