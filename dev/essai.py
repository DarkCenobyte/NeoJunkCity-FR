"""Smoke test of the actual portable launcher in a temporary synthetic game."""
import importlib.util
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
from unittest.mock import patch


def permissions(pkg, root):
    """Teste la décision d’élever, sans afficher de demande UAC pendant les tests."""
    spec=importlib.util.spec_from_file_location('installer',pkg/'Traduction-FR.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    driver=module.Patch(root)

    def require(ok):
        if not ok:
            raise ValueError('Décision d’élévation incorrecte')

    def blocked(exception, action, **kwargs):
        try:
            driver.run(action,**kwargs)
        except exception:
            return
        raise ValueError('Refus attendu pour '+action)

    original_open=Path.open
    def denied(path,*args,**kwargs):
        if path.name=='NJC-FR.verrou':
            raise PermissionError(13,'Dossier protégé')
        return original_open(path,*args,**kwargs)

    def retry(action, name):
        require(name==root.resolve())
        with patch.object(Path,'open',original_open):
            module.Patch(name).run(action,worker=True)

    with patch.object(module,'closed'), patch.object(module,'WINDOWS',True), \
         patch.object(module,'is_admin',return_value=False) as admin, \
         patch.object(module,'elevate') as elevate:
        driver.run('installer')
        driver.run('desinstaller')
        require(not elevate.called)
        with patch.object(Path,'open',denied):
            driver.run('verifier')
            driver.run('desinstaller')
            blocked(module.ElevationRequired,'installer',worker=True)
            admin.return_value=True
            blocked(module.ElevationRequired,'installer')
            admin.return_value=False
            module.WINDOWS=False
            blocked(PermissionError,'installer')
            module.WINDOWS=True
            require(not elevate.called)
            elevate.side_effect=module.ElevationCancelled
            blocked(module.ElevationCancelled,'installer')
            require(elevate.call_count==1 and driver.state()=='original')
            elevate.side_effect=retry
            driver.run('installer')
            driver.run('installer')
            require(elevate.call_count==2 and driver.state()==module.VERSION)
            driver.run('desinstaller')
            require(elevate.call_count==3 and driver.state()=='original')
        with patch.object(driver,'change',side_effect=PermissionError('Lecture refusée')):
            blocked(PermissionError,'installer')
        locked=PermissionError(13,'Fichier verrouillé')
        locked.winerror=32
        with patch.object(Path,'rename',side_effect=locked):
            blocked(PermissionError,'installer')
        require(elevate.call_count==3 and driver.state()=='original')
    print('OK autorisations, annulation et refus sans nouvelle demande.')


def smoke():
    target='Windows' if sys.platform=='win32' else 'Linux'
    path=OUTPUT/filename(target)
    with tempfile.TemporaryDirectory() as work:
        steam=Path(work)/'steamapps'
        root=steam/'common'/'Jeu de test'
        data=root/'Neo Junk City_Data'
        data.mkdir(parents=True)
        (root/'Neo Junk City.exe').touch()
        acf=steam/'appmanifest_2378230.acf'
        def build(number='27463712',target=None):
            acf.write_text(f'"appid" "2378230"\n"buildid" "{number}"\n"TargetBuildID" "{target or number}"\n',
                           encoding='ascii')
        build()
        with zipfile.ZipFile(path) as archive:
            archive.extractall(root)
        pkg=root/'Patch-FR'
        if target=='Linux':
            command=['sh',str(pkg/'Traduction-FR.sh')]
        else:
            command=[str(pkg/'runtime/python.exe'),'-I','-S','-B',str(pkg/'Traduction-FR.py')]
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
        backup=root/'NJC-FR-originaux'

        def expect(condition, message):
            if not condition:
                raise ValueError(message)

        def buttons(state,remove=True):
            gui=(['xvfb-run','-a'] if target=='Linux' else [])+command
            result=subprocess.run([*gui,'--test-interface'],check=True,stdout=subprocess.PIPE,timeout=45)
            expected='state='+state+' add=normal remove='+('normal' if remove else 'disabled')
            expect(expected.encode() in result.stdout,repr(result.stdout))

        def run(action,refuse=False):
            result=subprocess.run([*command,'--'+action,str(root)],capture_output=True,timeout=45)
            expect(result.returncode==int(refuse),action+' '+repr(result.stdout+result.stderr))

        def original():
            for e in entries:
                p=data/e['path']
                observed=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
                expect(observed==e['before'],e['path'])
            expect(not backup.exists(),'Restes de la sauvegarde temporaire')

        def patched():
            for e in entries:
                p=data/e['path']
                expect(hashlib.sha256(p.read_bytes()).hexdigest()==e['after'],e['path'])
                if e['before']:
                    expect(hashlib.sha256((backup/p.name).read_bytes()).hexdigest()==e['before'],p.name)

        def restore(count):
            for e in entries[:count]:
                p=data/e['path']
                p.write_bytes((backup/p.name).read_bytes())

        def block_both():
            def snapshot():
                return {p.relative_to(root):(p.read_bytes(),p.stat().st_mtime_ns)
                        for base in (data,backup) for p in base.rglob('*') if p.is_file()}
            before=snapshot()
            for verb in ('installer','desinstaller'):
                run(verb,True)
                expect(snapshot()==before,'Modification malgré le refus de '+verb)

        original()
        permissions(pkg,root)
        original()
        buttons('original',False)
        run('installer')
        patched()
        run('verifier')
        restore(5)
        buttons('residual')
        # Un nouveau build, une mise à jour en cours ou un fichier inconnu
        # doivent bloquer les deux sens, même avec des sauvegardes valides.
        build('99999999')
        block_both()
        build(target='99999999')
        block_both()
        build()
        for f in (data/entries[0]['path'],data/entries[-1]['path'],backup/'level0'):
            previous=f.read_bytes()
            f.write_bytes(previous+b'?')
            block_both()
            f.write_bytes(previous)
        stamps=[(data/e['path']).stat().st_mtime_ns for e in entries[:5]]
        run('desinstaller')
        original()
        expect(stamps==[(data/e['path']).stat().st_mtime_ns for e in entries[:5]],'Originaux réécrits')
        run('installer')
        restore(5)
        run('installer')
        patched()
        restore(2)
        (data/entries[-1]['path']).unlink()
        buttons('partial')
        run('installer')
        patched()
        # Aucune restauration sans original certifié.
        missing=backup/'level0'
        payload=missing.read_bytes()
        missing.unlink()
        block_both()
        missing.write_bytes(payload)
        restore(5)
        for f in backup.iterdir():
            f.unlink()
        backup.rmdir()
        run('installer')
        patched()
        restore(5)
        for f in backup.iterdir():
            f.unlink()
        backup.rmdir()
        run('desinstaller')
        original()
        print('OK',target,'interface, réparation Steam, désinstallation, refus des autres builds.')


if __name__=='__main__':
    smoke()
