$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
 $dir=(Resolve-Path '../../../Neo Junk City_Data/Managed').Path
 $refs='mscorlib','netstandard','System','System.Core','UnityEngine.CoreModule','UnityEngine.UI','UnityEngine.UIModule','UnityEngine.ImageConversionModule','UnityEngine.TextCoreFontEngineModule','Unity.TextMeshPro' | ForEach-Object { '/reference:'+(Join-Path $dir ($_+'.dll')) }
 $csc=Join-Path (Split-Path (Get-Command dotnet).Source) ('sdk\'+(dotnet --version)+'\Roslyn\bincore\csc.dll')
 python -B words.py
 if($LASTEXITCODE){throw "Words failed"}
 dotnet $csc /nologo /target:library /nostdlib /deterministic /optimize /out:../runtime/out/Managed/NJCFrenchCredits.dll $refs /resource:Pixels.bin,NJC.Pixels FrenchCredits.cs Local.cs Glyphs.cs Words.g.cs Artwork.cs Narration.cs
 if($LASTEXITCODE){throw 'Compilation failed'}
 python hook.py
 if($LASTEXITCODE){throw 'Hook failed'}
} finally {Pop-Location}

