param([ValidateSet('Installer','Desinstaller')][string]$Action='Installer',[string]$Jeu='')
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Hash([string]$p) {
 $sha=[Security.Cryptography.SHA256]::Create()
 $inputFile=[IO.File]::OpenRead($p)
 try {return [BitConverter]::ToString($sha.ComputeHash($inputFile)).Replace('-','').ToLowerInvariant()}
 finally {$inputFile.Dispose();$sha.Dispose()}
}
function Check([string]$p,[string]$h) {
 if (!(Test-Path -LiteralPath $p -PathType Leaf) -or (Hash $p) -ne $h) {
  throw "Fichier absent ou différent de la version attendue ($p). Aucun écrasement de ce fichier. Vérifie la version 1.b et les autres modifications."
 }
}
function Expand-Delta($entry,$source,$target) {
 [byte[]]$original=@()
 if ($entry.before) {$original=[IO.File]::ReadAllBytes($source)}
 $file=[IO.File]::OpenRead((Join-Path $PSScriptRoot $entry.delta))
 try {
  $gz=[IO.Compression.GZipStream]::new($file,[IO.Compression.CompressionMode]::Decompress)
  $r=[IO.BinaryReader]::new($gz)
  $w=[IO.File]::Open($target,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write)
  try {
   if ([Text.Encoding]::ASCII.GetString($r.ReadBytes(4)) -ne 'NJC1') {throw 'Delta inconnu.'}
   while (($op=$r.ReadByte()) -ne 69) {
    if ($op -eq 67) {
     $off=$r.ReadInt32();$n=$r.ReadInt32()
     if ($off -lt 0 -or $n -lt 0 -or [long]$off+$n -gt $original.Length) {throw 'Copie invalide.'}
     $w.Write($original,$off,$n)
    } elseif ($op -eq 76) {
     $n=$r.ReadInt32()
     if ($n -lt 0 -or $n -gt $entry.size) {throw 'Bloc invalide.'}
     $b=$r.ReadBytes($n)
     if ($b.Length -ne $n) {throw 'Delta incomplet.'}
     $w.Write($b,0,$n)
    } else {throw 'Delta endommagé.'}
    if ($w.Length -gt $entry.size) {throw 'Taille incorrecte.'}
   }
   if ($w.Length -ne $entry.size) {throw 'Fichier incomplet.'}
  } finally {$w.Dispose();$r.Dispose();$gz.Dispose()}
 } finally {$file.Dispose()}
 Check $target $entry.after
}
if (!$Jeu) {
 $base=$PSScriptRoot
 for ($i=0;$i -lt 4 -and $base;$i++) {
  if (Test-Path -LiteralPath (Join-Path $base 'Neo Junk City_Data')) {$Jeu=$base;break}
  $base=Split-Path -Parent $base
 }
}
if (!$Jeu) {throw 'Décompresse le dossier du patch dans le dossier de Neo Junk City.'}
$root=(Resolve-Path -LiteralPath $Jeu).Path
$data=Join-Path $root 'Neo Junk City_Data'
$save=Join-Path $root 'NJC-FR-originaux'
$install=$Action -eq 'Installer'
if (Get-Process -Name 'Neo Junk City' -ErrorAction SilentlyContinue) {throw 'Ferme Neo Junk City avant de continuer.'}
$entries=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$originals=@('resources.assets','level0','Managed/Assembly-CSharp.dll','sharedassets0.assets','resources.assets.resS')
$allowed=$originals+@('StreamingAssets/EmailData_FR.txt','StreamingAssets/French.json','StreamingAssets/FrenchCredits.png','Managed/NJCFrenchCredits.dll')
if ($entries.Count -ne $allowed.Count) {throw 'Manifeste incomplet.'}
if ($install -and (Test-Path -LiteralPath $save)) {throw "Le dossier $save existe déjà. Si le patch est installé, désinstalle-le avant toute nouvelle installation."}
$stage=Join-Path $root ('NJC-FR-travail-'+[guid]::NewGuid().ToString('N'))
$jobs=@()
for ($i=0;$i -lt $entries.Count;$i++) {
 $e=$entries[$i]
 $leaf=[IO.Path]::GetFileName($allowed[$i])
 if ($e.path -cne $allowed[$i] -or $e.delta -cne ($leaf+'.njc') -or ([bool]$e.before -ne ($i -lt $originals.Count))) {throw 'Manifeste invalide.'}
 $src=Join-Path $data $e.path
 $old=Join-Path $save $leaf
 if ($install) {
  if ($e.before) {Check $src $e.before}
  elseif (Test-Path -LiteralPath $src) {throw "Un fichier additionnel existe déjà. Mets-le de côté avant de continuer ($src)."}
 } else {
  Check $src $e.after
  if ($e.before) {Check $old $e.before}
 }
 $jobs+= [pscustomobject]@{entry=$e;src=$src;old=$old;tmp=(Join-Path $stage $leaf);moved=$false;placed=$false}
}
[void][IO.Directory]::CreateDirectory($stage)
$ready=$false
$rolledBack=$false
try {
 if ($install) {
  foreach ($j in $jobs) {Write-Host ('Préparation de '+$j.entry.path);Expand-Delta $j.entry $j.src $j.tmp}
  [void][IO.Directory]::CreateDirectory($save)
 }
 foreach ($j in $jobs) {
  if ($install) {
   if ($j.entry.before) {[IO.File]::Move($j.src,$j.old);$j.moved=$true}
   [IO.File]::Move($j.tmp,$j.src);$j.placed=$true
   Check $j.src $j.entry.after
  } else {
   [IO.File]::Move($j.src,$j.tmp);$j.moved=$true
   if ($j.entry.before) {[IO.File]::Move($j.old,$j.src);$j.placed=$true;Check $j.src $j.entry.before}
  }
 }
 $ready=$true
} catch {
 $cause=$_
 for ($i=$jobs.Count-1;$i -ge 0;$i--) {
  $j=$jobs[$i]
  if ($install) {
   if ($j.placed) {[IO.File]::Move($j.src,$j.tmp)}
   if ($j.moved) {[IO.File]::Move($j.old,$j.src)}
  } else {
   if ($j.placed) {[IO.File]::Move($j.src,$j.old)}
   if ($j.moved) {[IO.File]::Move($j.tmp,$j.src)}
  }
 }
 $rolledBack=$true
 throw $cause
} finally {
 if ($ready -or ($install -and $rolledBack)) {
  foreach ($j in $jobs) {if ([IO.File]::Exists($j.tmp)) {[IO.File]::Delete($j.tmp)}}
 }
 foreach ($folder in @($stage,$save)) {
  if ([IO.Directory]::Exists($folder) -and [IO.Directory]::GetFileSystemEntries($folder).Length -eq 0) {[IO.Directory]::Delete($folder)}
 }
}
if ($install) {Write-Host 'Patch installé et vérifié. Sélectionne Français sur l''écran titre. Conserve NJC-FR-originaux.'}
else {Write-Host 'Les fichiers d''origine ont été restaurés et vérifiés.'}
