"""Neo Junk City FR. Patch hors ligne pour la version Steam Windows (native ou Proton)."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import queue
import re
import shutil
import struct
import subprocess
import sys
import threading

HERE = Path(__file__).resolve().parent
VERSION = '1.1.1'
BUILD_ID = '27463712'
BUILD = 'v1.C · '+BUILD_ID
GAME = 'Neo Junk City'
ORIGINALS = 'NJC-FR-originaux'
FILES = ('resources.assets', 'level0', 'Managed/Assembly-CSharp.dll',
         'sharedassets0.assets', 'resources.assets.resS',
         'StreamingAssets/EmailData_FR.txt', 'StreamingAssets/French.json',
         'StreamingAssets/FrenchCredits.png', 'Managed/NJCFrenchCredits.dll')
WINDOWS = sys.platform == 'win32'


def require(valid, message):
    if not valid:
        raise ValueError(message)


def digest(file):
    with file.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def is_game(root):
    return (root/(GAME+'.exe')).is_file() and (root/(GAME+'_Data')).is_dir()


def detect():
    for parent in (HERE, *HERE.parents[:3]):
        if is_game(parent):
            return parent
    roots = []
    if WINDOWS:
        import winreg
        for hive, prefix, key in [(winreg.HKEY_CURRENT_USER, '', 'SteamPath'),
                                  (winreg.HKEY_LOCAL_MACHINE, 'WOW6432Node\\', 'InstallPath'),
                                  (winreg.HKEY_LOCAL_MACHINE, '', 'InstallPath')]:
            try:
                with winreg.OpenKey(hive, 'SOFTWARE\\'+prefix+'Valve\\Steam') as sub:
                    roots.append(Path(winreg.QueryValueEx(sub, key)[0]))
            except OSError:
                pass
    else:
        roots.extend(Path.home()/d for d in ('.local/share/Steam', '.steam/steam',
                     '.steam/root', '.var/app/com.valvesoftware.Steam/.local/share/Steam',
                     'snap/steam/common/.local/share/Steam'))
        if os.getenv('XDG_DATA_HOME'):
            roots.append(Path(os.environ['XDG_DATA_HOME'])/'Steam')
    libraries = list(roots)
    for steam in roots:
        try:
            vdf = (steam/'steamapps/libraryfolders.vdf').read_text('utf-8-sig')
            for item in re.findall(r'^\s*"(?:path|\d+)"\s*"([^"]+)"', vdf, re.M | re.I):
                libraries.append(Path(item.replace('\\\\','\\')))
        except (OSError, UnicodeError):
            continue
    for lib in libraries:
        game = lib/'steamapps/common'/GAME
        if game.is_absolute() and is_game(game):
            return game
    return None


def closed():
    if WINDOWS:
        tool = Path(os.environ['SystemRoot'])/'System32/tasklist.exe'
        listing = subprocess.run([tool, '/FI', 'IMAGENAME eq '+GAME+'.exe','/NH','/FO','CSV'],
                                 capture_output=True, timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
        require(not listing.returncode, "Impossible de vérifier si le jeu est fermé.")
        running = b'neo junk city.exe' in listing.stdout.lower()
    else:
        running = False
        for cmd in Path('/proc').glob('[0-9]*/cmdline'):
            try:
                # The Wine process can appear as an .exe or a Windows path.
                exe = cmd.read_bytes().split(b'\0',1)[0].replace(b'\\',b'/')
                if exe.rsplit(b'/',1)[-1].lower() == b'neo junk city.exe':
                    running = True
                    break
            except OSError:
                continue
    require(not running, 'Fermez Neo Junk City avant de continuer.')


def stream_delta(source, patch, dest, length):
    """NJC1. Copy bounded slices of a local file or insert French data."""
    def number():
        return struct.unpack('<I', delta.read(4))[0]
    with gzip.open(patch,'rb') as delta, dest.open('xb') as out:
        require(delta.read(4)==b'NJC1', 'Format de patch incorrect.')
        while True:
            op = delta.read(1)
            if op==b'E':
                break
            if op==b'C' and source is not None:
                part = source
                pos = number()
                if pos!=part.tell():
                    part.seek(pos)
            elif op==b'L':
                part = delta
            else:
                raise ValueError('Instruction de copie incorrecte.')
            count = number()
            require(out.tell()+count<=length, 'Taille de bloc incorrecte.')
            while count:
                buf = part.read(min(count, 512*1024))
                require(buf, 'Fichier incomplet.')
                out.write(buf)
                count -= len(buf)
        require(out.tell()==length and not delta.read(1), 'Archive incomplète.')
        out.flush()
        os.fsync(out.fileno())


def plain(p):
    require(not (p.is_symlink() or getattr(p,'is_junction',lambda:False)()),
            'Lien inattendu dans le dossier du jeu.\n'+str(p))


def checked(p, expected):
    require(p.is_file() and digest(p)==expected, 'Fichier absent ou différent du fichier attendu.\n'+str(p))


class ElevationRequired(PermissionError):
    """Refus d’écriture ciblé. Aucun redémarrage pour une lecture ou un fichier occupé."""


class ElevationCancelled(Exception):
    pass


def game_write(operation, *args, **kwargs):
    # Ne couvre que la création du verrou, des dossiers et les renommages du jeu.
    try:
        return operation(*args, **kwargs)
    except PermissionError as error:
        # L’ouverture du verrou passe par le CRT et peut ne fournir que errno.
        code = getattr(error, 'winerror', None)
        if not WINDOWS or (code!=5 and not (code is None and error.errno==13)):
            raise
        raise ElevationRequired('Windows refuse l’écriture dans le dossier du jeu.') from error


def is_admin():
    import ctypes as c
    shell=c.WinDLL('shell32.dll',winmode=0x800)
    return bool(shell.IsUserAnAdmin())


def elevate(action, root):
    """L’UAC ne concerne que l’opération demandée. L’interface reste sans élévation."""
    import ctypes as c
    from ctypes import wintypes as w
    require(WINDOWS and action in ('installer','desinstaller'), 'Action non autorisée.')

    class ExecuteInfo(c.Structure):
        _fields_=[
            ('cbSize',w.DWORD),('fMask',w.DWORD),('hwnd',w.HWND),
            ('lpVerb',w.LPCWSTR),('lpFile',w.LPCWSTR),('lpParameters',w.LPCWSTR),
            ('lpDirectory',w.LPCWSTR),('nShow',c.c_int),('hInstApp',w.HINSTANCE),
            ('lpIDList',c.c_void_p),('lpClass',w.LPCWSTR),('hkeyClass',w.HKEY),
            ('dwHotKey',w.DWORD),('hIcon',w.HANDLE),('hProcess',w.HANDLE)]

    def api(dll, name, result, *args):
        fun=getattr(dll,name)
        fun.argtypes=args
        fun.restype=result
        return fun

    shell=c.WinDLL('shell32.dll',use_last_error=True,winmode=0x800)
    kernel=c.WinDLL('kernel32.dll',use_last_error=True,winmode=0x800)
    ole=c.WinDLL('ole32.dll',use_last_error=True,winmode=0x800)
    start=api(shell,'ShellExecuteExW',w.BOOL,c.POINTER(ExecuteInfo))
    wait=api(kernel,'WaitForSingleObject',w.DWORD,w.HANDLE,w.DWORD)
    result=api(kernel,'GetExitCodeProcess',w.BOOL,w.HANDLE,c.POINTER(w.DWORD))
    close=api(kernel,'CloseHandle',w.BOOL,w.HANDLE)
    init=api(ole,'CoInitializeEx',c.c_long,c.c_void_p,w.DWORD)
    done=api(ole,'CoUninitialize',None)
    exe=Path(sys.executable).resolve(strict=True)
    params=['-I','-S','-B',str(Path(__file__).resolve(strict=True)),
            '--elevated','--'+action,str(Path(root).resolve(strict=True))]
    info=ExecuteInfo()
    info.cbSize=c.sizeof(info)
    info.fMask=0x40 | 0x100 | 0x400  # NOCLOSEPROCESS, NOASYNC, FLAG_NO_UI
    info.lpVerb='runas'
    info.lpFile=str(exe)
    info.lpDirectory=str(exe.parent)
    info.lpParameters=subprocess.list2cmdline(params)
    info.nShow=0
    hr=init(None,0x2 | 0x4)  # APARTMENTTHREADED | DISABLE_OLE1DDE
    require(hr>=0,'Impossible de préparer la demande Windows.')
    try:
        if not start(c.byref(info)):
            error=c.get_last_error()
            if error==1223:
                raise ElevationCancelled('Autorisation annulée. Aucune modification appliquée.')
            raise c.WinError(error)
        require(info.hProcess,'Windows n’a pas confirmé le lancement du patch.')
        try:
            code=w.DWORD()
            if wait(info.hProcess,0xffffffff)!=0 or not result(info.hProcess,c.byref(code)):
                raise c.WinError(c.get_last_error())
            require(code.value==0,'L’opération administrateur a échoué. Vérifiez le dossier et ses permissions.')
        finally:
            close(info.hProcess)
    finally:
        done()


class Patch:
    def __init__(self, root, progress=lambda *_:None, package=HERE/'patch'):
        self.root = Path(root).resolve(strict=True)
        require(is_game(self.root), 'Sélectionnez le dossier contenant Neo Junk City.exe.')
        self.data = self.root/(GAME+'_Data')
        self.backup = self.root/ORIGINALS
        self.progress = progress
        self.package = package
        self.entries = json.loads((package/'manifest.json').read_bytes())
        require(tuple(e['path'] for e in self.entries)==FILES, 'Manifeste incorrect.')
        for i,e in enumerate(self.entries):
            name = Path(e['path']).name
            require(e['delta']==name+'.njc' and (i<5)==bool(e['before'])
                    and 0<e['size']<1024**3, 'Entrée de manifeste incorrecte.')
            e.update(live=self.data/e['path'], saved=self.backup/name, name=name)

    def check_build(self):
        # Sur une copie hors de Steam, les empreintes des fichiers restent obligatoires.
        common = self.root.parent
        if common.name.lower()!='common' or common.parent.name.lower()!='steamapps':
            return
        manifest = common.parent/'appmanifest_2378230.acf'
        require(manifest.is_file(), 'Manifeste Steam introuvable. Vérifiez le dossier du jeu.')
        info = manifest.read_text(encoding='utf-8-sig')
        def field(key, optional=False):
            values = re.findall(r'^\s*"'+key+r'"\s*"(\d+)"\s*$', info, re.I | re.M)
            if optional and not values:
                return None
            require(len(values)==1, 'Manifeste Steam incomplet. Attendez la fin de la mise à jour.')
            return values[0]
        installed = field('buildid')
        require(field('appid')=='2378230' and installed==BUILD_ID,
                'Build Steam '+installed+' détecté. Ce patch exige '+BUILD+'.\n'
                'Conservez vos originaux et attendez un patch compatible.')
        require(field('TargetBuildID',True) in (None,'0',installed),
                'Mise à jour Steam en attente. Laissez Steam terminer et vérifiez le build.')

    def state(self):
        self.check_build()
        for p in (self.data, self.data/'Managed', self.data/'StreamingAssets',self.backup):
            plain(p)
            require(p.is_dir() or (p==self.backup and not p.exists()), 'Dossier absent ou non reconnu.\n'+str(p))
        self.saved = self.backup.exists()
        backups = {p.name for p in self.backup.iterdir()} if self.saved else set()
        require(backups <= {e['name'] for e in self.entries if e['before']},
                'Contenu inattendu dans NJC-FR-originaux. Conservez ce dossier.')
        profiles = {VERSION:[e['after'] for e in self.entries]}
        for line in (self.package/'versions.txt').read_text('ascii').splitlines():
            version,*values = line.split()
            require(len(values)==len(self.entries) and version not in profiles and
                    all(re.fullmatch('[a-f0-9]{64}',v) for v in values),'Historique de versions incorrect.')
            profiles[version] = values
        # Steam peut restaurer tout ou partie des fichiers du jeu sans retirer les ajouts.
        # Chaque octet à remplacer doit appartenir à ce build ou à une VF connue de ce build.
        for i,e in enumerate(self.entries):
            self.progress(2+i*3,'Vérification de '+e['name'])
            p = e['live']
            plain(p)
            e['current'] = digest(p) if p.exists() else None
            e['backed'] = e['name'] in backups
            if e['backed']:
                plain(e['saved'])
                checked(e['saved'],e['before'])
            if e['current']!=e['before']:
                require(any(e['current']==row[i] for row in profiles.values()),
                        'Fichier absent ou non reconnu : '+e['path']+'\n'
                        'Version attendue : Steam '+BUILD+'. Conservez vos originaux.')
                require(not e['before'] or e['backed'],
                        'Copie d’origine manquante pour '+e['name']+'.\n'
                        'Vérifiez les fichiers dans Steam avant de relancer le patch.')
        current = [e['current'] for e in self.entries]
        for version,values in profiles.items():
            if current==values:
                return version
        if all(e['current']==e['before'] for e in self.entries if e['before']):
            if any(e['current'] for e in self.entries if not e['before']):
                return 'residual'
            return 'saved' if self.saved else 'original'
        return 'partial'

    def run(self, action, *, worker=False):
        require(action in ('installer','desinstaller','verifier'), 'Action inconnue.')
        self.check_build()
        if action=='verifier':
            return self.describe(self.state())
        closed()
        try:
            return self.change(action)
        except ElevationRequired:
            # La transaction éventuelle est déjà annulée et le verrou libéré.
            if worker or not WINDOWS or is_admin():
                raise
            # Même si le verrou est inaccessible, ne jamais demander l’UAC pour
            # une version inconnue, un dossier incorrect ou une action inutile.
            state=self.state()
            if self.finished(action,state):
                return self.describe(state)
            closed()
            self.progress(30,'Autorisation Windows nécessaire pour écrire dans ce dossier…')
            elevate(action,self.root)
            require(self.finished(action,self.state()),'Vérification après autorisation impossible.')
            return self.success(action)

    @staticmethod
    def describe(state):
        return {
            'original':'Jeu d’origine compatible.',
            'saved':'Jeu d’origine compatible. Copies de secours présentes.',
            'residual':'Jeu restauré. Des fichiers de la VF subsistent.',
            'partial':'Installation partielle de la VF. Réparation possible.'
        }.get(state,'VF '+state+' vérifiée.')

    @staticmethod
    def finished(action,state):
        return state==(VERSION if action=='installer' else 'original')

    @staticmethod
    def success(action):
        if action=='desinstaller':
            return 'Désinstallation terminée. Les fichiers d’origine ont été vérifiés.'
        return 'VF installée et vérifiée. Sélectionnez Français sur l’écran titre.'

    def change(self, action):
        lock = self.root/'NJC-FR.verrou'
        plain(lock)
        if lock.exists():
            raise OSError("Un autre exemplaire du patch est en cours d’utilisation ou a été interrompu.")
        try:
            guard = game_write(lock.open,'x')
        except FileExistsError:
            raise OSError("Un autre exemplaire du patch est en cours d’utilisation ou a été interrompu.")
        try:
            state = self.state()
            if self.finished(action,state):
                return self.describe(state)
            self.apply(action=='installer')
            return self.success(action)
        finally:
            guard.close()
            lock.unlink()

    def apply(self, install):
        work = [e for e in self.entries if not install or e['current']!=e['after']]
        if install:
            require(shutil.disk_usage(self.root).free>=sum(e['size'] for e in work)+16*1024**2,
                    'Espace libre insuffisant. Prévoyez 700 Mo.')
        stage = self.root/('NJC-FR-temp-'+os.urandom(12).hex())
        # Les fichiers déplacés conservent leurs ACL sur NTFS. Hériter des droits du jeu
        # permet au joueur de les lire même si un autre compte autorise l’opération.
        game_write(stage.mkdir,mode=0o777 if WINDOWS else 0o700)
        rollback = []
        retain = created = False

        def move(src,dst):
            plain(src)
            plain(dst)
            require(not dst.exists(),'Fichier déjà présent.\n'+str(dst))
            if WINDOWS and getattr(src.stat(),'st_file_attributes',0) & 1:
                raise PermissionError('Fichier en lecture seule : '+str(src))
            game_write(src.rename,dst)
            rollback.append((dst,src))

        try:
            if install and not self.saved:
                game_write(self.backup.mkdir)
                created = True
            if WINDOWS and hasattr(os,'O_TEMPORARY'):
                # Une ACL peut différer dans Managed ou StreamingAssets. Avant
                # tout déplacement, vérifier qu’un retour arrière y serait possible.
                dirs={e['live'].parent for e in work if install or e['current']!=e['before']}
                if any(e['before'] and install!=e['backed'] for e in work):
                    dirs.add(self.backup)
                for folder in sorted(dirs):
                    plain(folder)
                    flags=os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_TEMPORARY
                    fd=game_write(os.open,folder/(stage.name+'.probe'),flags,0o600)
                    os.close(fd)  # Suppression automatique de la sonde, même en cas d’arrêt brutal.
            if install:
                for i,e in enumerate(work):
                    self.progress(32+40*i//len(work),'Préparation de '+e['name'])
                    pending = stage/(e['name']+'.new')
                    source = e['saved'] if e['backed'] else e['live']
                    part = source.open('rb') if e['before'] else None
                    try:
                        stream_delta(part,self.package/e['delta'],pending,e['size'])
                    finally:
                        if part:
                            part.close()
                    checked(pending,e['after'])
            closed()
            self.check_build()
            for i,e in enumerate(work):
                self.progress(74+20*i//len(work),('Installation de ' if install else 'Restauration de ')+e['name'])
                if not install and e['current']==e['before']:
                    # Ne jamais réécrire un fichier déjà restauré par Steam.
                    if e['backed']:
                        checked(e['live'],e['before'])
                        duplicate = stage/(e['name']+'.old')
                        move(e['saved'],duplicate)
                        checked(duplicate,e['before'])
                    continue
                if e['current']:
                    saved = e['saved'] if install and e['before'] and not e['backed'] else stage/(e['name']+'.old')
                    move(e['live'],saved)
                    checked(saved,e['current'])
                if install:
                    move(stage/(e['name']+'.new'),e['live'])
                elif e['before']:
                    move(e['saved'],e['live'])
            self.progress(96,'Vérification finale')
            for e in self.entries:
                plain(e['live'])
                key = e['after'] if install else e['before']
                if key:
                    checked(e['live'],key)
                else:
                    require(not e['live'].exists(),'Un fichier est apparu pendant la restauration.')
                if install and e['before']:
                    checked(e['saved'],e['before'])
            self.check_build()
        except BaseException:
            try:
                for src,dst in reversed(rollback):
                    plain(dst)
                    require(not dst.exists(),'Fichier apparu lors de la restauration.')
                    src.rename(dst)
            except BaseException as exc:
                retain = True
                raise OSError('Restauration interrompue. Conservez les fichiers de secours.\n'+str(stage)) from exc
            raise
        finally:
            if not retain:
                for e in work:
                    for ext in ('.old','.new'):
                        (stage/(e['name']+ext)).unlink(missing_ok=True)
                stage.rmdir()
                if (created or not install) and self.backup.is_dir() and not any(self.backup.iterdir()):
                    self.backup.rmdir()

def gui(smoke=False):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    window = tk.Tk()
    if smoke:
        window.withdraw()
    window.title('Neo Junk City  ·  Traduction française '+VERSION)
    bg, ink, blue, dim, pink = '#f6f7fc','#171934','#1554ad','#435270','#ffd4e9'
    body = 'Segoe UI' if WINDOWS else 'DejaVu Sans'
    window.configure(bg=bg)
    window.resizable(True,False)
    window.columnconfigure(0,weight=1)
    head = tk.Frame(window,bg=ink,padx=24,pady=14)
    head.grid(row=0,column=0,sticky='ew')
    head.columnconfigure(0,weight=1)

    def label(parent,text,size=10,color=ink,strong=False,**options):
        return tk.Label(parent,text=text,fg=color,bg=parent['bg'],anchor='w',justify='left',
                        font=(body,size,'bold' if strong else 'normal'),**options)

    label(head,'Neo Junk City',21,'white',True).grid(row=0,column=0,sticky='w')
    label(head,'FRANÇAIS   /   '+VERSION,11,'#57f5ec',True).grid(row=0,column=1,sticky='e')
    label(head,'Traduction non officielle de DarkCenobyte  ·  Steam '+BUILD,10,'#e1e5ff').grid(
        row=1,column=0,columnspan=2,sticky='w',pady=(4,0))
    tk.Frame(window,bg='#48dfd8',height=3).grid(row=1,column=0,sticky='ew')
    main = tk.Frame(window,bg=bg,padx=24,pady=18)
    main.grid(row=2,column=0,sticky='ew')
    main.columnconfigure(0,weight=1)
    label(main,'Dossier du jeu',11,ink,True).grid(row=0,column=0,sticky='w')
    folder=tk.StringVar()
    entry=ttk.Entry(main,textvariable=folder,state='readonly',font=(body,10),width=53)
    entry.grid(row=1,column=0,pady=(8,10),sticky='ew',ipady=4)
    hint=label(main,'',10,dim,height=2,wraplength=560)
    hint.grid(row=2,column=0,columnspan=2,sticky='ew',pady=(2,14))
    hint.bind('<Configure>',lambda ev:hint.configure(wraplength=max(350,ev.width-8)))
    bar=ttk.Progressbar(main,maximum=100)
    bar.grid(row=3,column=0,columnspan=2,sticky='ew')
    status=label(main,'',10,ink,True,wraplength=550)
    status.grid(row=4,column=0,columnspan=2,sticky='ew',pady=(7,17))
    panel=tk.Frame(main,bg=bg)
    panel.grid(row=5,column=0,columnspan=2,sticky='e')
    events=queue.Queue()
    busy=False

    def button(parent,title,cmd,primary=False):
        return tk.Button(parent,text=title,command=cmd,font=(body,10,'bold'),relief='flat',
                         padx=16,pady=7,borderwidth=1,highlightthickness=0,cursor='hand2',
                         bg=blue if primary else '#e4e9f4',fg='white' if primary else ink,
                         activebackground='#123d85' if primary else '#d3ddf2',
                         activeforeground='white' if primary else ink)

    def display(state):
        nonlocal current
        current = state
        captions = {
            'original': ('Installer','Le jeu est compatible. Le patch conservera les originaux pour la désinstallation.'),
            'saved': ('Installer','Les fichiers du jeu sont d’origine. Les copies de secours ont été vérifiées.'),
            'residual': ('Réinstaller','Le jeu a été restauré. Désinstaller retirera les fichiers restants de la VF.'),
            'partial': ('Réparer','La VF est partiellement installée. Les originaux nécessaires ont été vérifiés.'),
            VERSION: ('Vérifier','La traduction est à jour. Gardez le dossier NJC-FR-originaux pour la désinstallation.'),
            None: ('Installer','Choisissez le dossier contenant Neo Junk City.exe.'),
        }
        title, note = captions.get(state,('Mettre à jour',f'VF {state} détectée. Les originaux ont été vérifiés.'))
        add.configure(text=title,state='normal' if state else 'disabled')
        remove.configure(state='normal' if state and state!='original' else 'disabled')
        browse.configure(state='normal')
        bar['value']=0
        hint.configure(text=note)
        status.configure(text='Fermez le jeu avant de continuer.' if state else 'En attente du dossier Steam.')

    def select(path):
        folder.set(str(path) if path else '')
        entry.xview_moveto(1)
        display(None)
        if path is not None and is_game(path):
            run('inspecter')

    def choose():
        choice=filedialog.askdirectory(parent=window,mustexist=True,initialdir=folder.get() or str(Path.home()),
                                       title='Dossier contenant Neo Junk City.exe')
        if choice:
            select(Path(choice))

    def poll():
        nonlocal busy
        while not events.empty():
            kind,text=events.get()
            if isinstance(kind,int):
                status.configure(text=text)
                bar['value']=kind
                continue
            busy=False
            if kind=='cancel':
                display(current)
                status.configure(text=text)
            elif kind=='error':
                display(None)
                status.configure(text='Opération interrompue. Vérifiez le dossier.')
                if not smoke:
                    messagebox.showerror('Neo Junk City FR',text,parent=window)
            elif kind=='inspection':
                display(text)
            else:
                state, message = text
                display(state)
                bar['value']=100
                status.configure(text=message)
        if busy:
            window.after(70,poll)

    def run(action):
        nonlocal busy
        root=folder.get()
        if busy or (action=='desinstaller' and not messagebox.askyesno('Désinstaller la traduction',
                'Retirer les fichiers de la VF et retrouver le jeu d’origine ?\n\n'+root,default='no',parent=window)):
            return
        busy=True
        for item in (add,remove,browse):
            item.configure(state='disabled')
        if action=='inspecter':
            hint.configure(text='Vérification du build et des fichiers présents…')
        def task():
            try:
                patch=Patch(root,lambda n,s:events.put((n,s)))
                if action=='inspecter':
                    events.put(('inspection',patch.state()))
                else:
                    message=patch.run(action)
                    state='original' if action=='desinstaller' else VERSION if action=='installer' else patch.state()
                    events.put(('ok',(state,message)))
            except ElevationCancelled as err:
                events.put(('cancel',str(err)))
            except Exception as err:
                events.put(('error',str(err) or 'Vérifiez les fichiers de l’archive.'))
        threading.Thread(target=task).start()
        window.after(70,poll)

    current=None
    browse=button(main,'Parcourir…',choose)
    browse.grid(row=1,column=1,padx=(12,0))
    remove=button(panel,'Désinstaller',lambda:run('desinstaller'))
    remove.pack(side='left',padx=(0,12))
    add=button(panel,'Installer',lambda:run('verifier' if current==VERSION else 'installer'),True)
    add.pack(side='left')
    window.protocol('WM_DELETE_WINDOW',lambda: None if busy else window.destroy())
    select(detect())
    window.update_idletasks()
    window.minsize(window.winfo_reqwidth()+30,window.winfo_reqheight())
    if smoke:
        def finish():
            if busy:
                window.after(60,finish)
                return
            print('Tk',window.tk.call('info','patchlevel'),window.winfo_reqwidth(),window.winfo_reqheight(),
                  'state='+str(current),'add='+str(add['state']),'remove='+str(remove['state']),
                  add['text'],folder.get())
            window.destroy()
        window.after(60,finish)
    window.mainloop()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    for key in ('installer','desinstaller','verifier'):
        group.add_argument('--'+key,type=Path,metavar='DOSSIER')
    group.add_argument('--test-interface',action='store_true',help=argparse.SUPPRESS)
    parser.add_argument('--elevated',action='store_true',help=argparse.SUPPRESS)
    options=parser.parse_args()
    if options.elevated:
        require(WINDOWS and (options.installer or options.desinstaller) and is_admin(),
                'Les droits administrateur requis n’ont pas été accordés.')
    for key in ('installer','desinstaller','verifier'):
        path=getattr(options,key)
        if path is not None:
            message=Patch(path).run(key, worker=options.elevated)
            if sys.stdout is not None:
                print(message)
            return
    gui(options.test_interface)


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        if '--elevated' in sys.argv and WINDOWS:
            try:
                import ctypes
                ctypes.WinDLL('user32.dll',winmode=0x800).MessageBoxW(
                    None,str(exc) or 'Échec de l’opération.', 'Neo Junk City FR',0x10)
            except Exception:
                pass
        elif len(sys.argv)==1:
            try:
                from tkinter import messagebox
                messagebox.showerror('Neo Junk City FR',str(exc))
            except Exception:
                pass
        sys.exit(str(exc) or 'Impossible de lancer le patch.')
