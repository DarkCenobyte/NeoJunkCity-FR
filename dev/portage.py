"""Rapport local, en lecture seule sur le nouveau jeu. Aucun patch automatique."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import atelier
from speech import obj, read, int4

HERE = Path(__file__).resolve().parent
OUT = HERE.parent/'Sorties'


def load_new(file, number):
    data=file.read_bytes()
    for i,_,o,n,_ in obj(data):
        if i!=number:
            continue
        v=data[o:o+n]
        count=int4(v,256)
        if not 1000<count<100000:
            break
        rows=list(read(v))
        if len(set(r['id'] for r in rows))!=count or rows[-1]['end']+52>n:
            break
        return rows
    raise ValueError("Catalogue absent ou schéma différent. Revoir speech.py et le numéro d’objet.")


def compare(old, new):
    index={r['id']:r for r in old}
    if len(index)!=len(old):
        raise ValueError('Numéros en double dans la référence')
    by_id={r['id']:r for r in new}
    review={'ajouts':[], 'modifications':[], 'retraits':[], 'contexte':[], 'officielle':[]}
    safe={}
    for i,r in by_id.items():
        ref=index.get(i)
        item=dict(id=i,scene=r['scene'],personnage=r['who'],anglais=r['en'])
        if len(r['langs'])!=10 or r['langs'][-1]:
            review['officielle'].append(item)
        if ref is None:
            review['ajouts'].append(item)
            continue
        if ref['anglais']!=r['en'] or ref['scene']!=r['scene'] or ref['personnage']!=r['who']:
            key='modifications' if ref['anglais']!=r['en'] else 'contexte'
            review[key].append(dict(item,ancienne=ref))
            continue
        safe[i]=ref['francais']
    review['retraits']=[r for r in old if r['id'] not in by_id]
    return review,safe


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('jeu',type=Path,help='Dossier du nouveau jeu Steam sans patch')
    parser.add_argument('--objet',type=int,default=14517)
    parser.add_argument('--reference',type=Path,default=HERE/'catalogue-local.json')
    args=parser.parse_args()
    base=args.jeu.resolve()/'Neo Junk City_Data'
    ref=json.loads(args.reference.read_bytes())
    rows=load_new(base/'resources.assets',args.objet)
    report,safe=compare(ref,rows)
    print({k:len(v) for k,v in report.items()},'reprises possibles',len(safe))
    if report['officielle']:
        print('ATTENTION. Vérifier les langues et emplacements réservés avant toute reconstruction.')
    hashes={}
    for f in ('resources.assets','resources.assets.resS','level0','sharedassets0.assets',
              'Managed/Assembly-CSharp.dll','StreamingAssets/EmailData.txt'):
        with (base/f).open('rb') as raw:
            hashes[f]=hashlib.file_digest(raw,'sha256').hexdigest()
    dest=OUT/('portage-'+hashes['resources.assets'][:12])
    dest.mkdir(exist_ok=True,parents=True)
    for name,value in [('rapport',report),('candidats',safe),('empreintes',hashes)]:
        atelier.local(dest/(name+'.json'),atelier.encode(value))
    print("Rapport privé. Vérifier aussi les scènes, le journal, les courriels et les textures.",dest)


if __name__=='__main__':
    if not __debug__:
        sys.exit('Conservez les contrôles Python activés.')
    main()
