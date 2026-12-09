$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
 $null=[Reflection.Assembly]::LoadFrom((Resolve-Path '../runtime/bin/Debug/net8.0/Mono.Cecil.dll'))
 $resolver=[Mono.Cecil.DefaultAssemblyResolver]::new()
 $resolver.AddSearchDirectory((Resolve-Path '../runtime/out/Managed'))
 $resolver.AddSearchDirectory((Resolve-Path '../../../Neo Junk City_Data/Managed'))
 $params=[Mono.Cecil.ReaderParameters]::new()
 $params.AssemblyResolver=$resolver
 $old=[Mono.Cecil.AssemblyDefinition]::ReadAssembly((Resolve-Path 'base.dll'),$params)
 $new=[Mono.Cecil.AssemblyDefinition]::ReadAssembly((Resolve-Path '../runtime/out/Managed/Assembly-CSharp.dll'),$params)
 $n=0
 foreach($t in $old.MainModule.GetTypes()){
  foreach($m in $t.Methods){
   $v=$new.MainModule.LookupToken($m.MetadataToken)
   if($m.FullName -ne $v.FullName){throw 'Changed token'}
   if($m.MetadataToken.RID -eq 1072){
    $call=$v.Body.Instructions[8].Operand.Resolve()
    if($call.FullName -ne 'System.Void NJC.FrenchCredits::Frame(System.Object,System.Int32,System.Object,System.Single,System.Single)'){throw 'Missing credit function'}
    if($v.Body.Instructions[1].Operand.FullName -ne 'System.Int32 AC.Options::GetLanguage()'){throw 'Language hook'}
   }elseif($m.MetadataToken.RID -in 3127,8743,1141,18861,20945,2786,11804,11827,11828,11833,2259,6550,18245){
    $hooks=@($v.Body.Instructions|Where-Object {$_.OpCode.Name -eq 'call' -and $_.Operand.DeclaringType.FullName -eq 'NJC.FrenchCredits'})
    if($hooks.Count -ne 1 -or !$hooks[0].Operand.Resolve()){throw "Missing hook $m"}
    $expected=@{3127='NarrationSpacing';8743='Narration';2259='Artwork';6550='Victory';18245='Victory'}[[int]$m.MetadataToken.RID]
    if($expected -and $hooks[0].Operand.Name -ne $expected){throw "Incorrect graphic hook $m"}
    $oi=$m.Body.Instructions;$ni=$v.Body.Instructions
    $delta=$ni.Count-$oi.Count
    $start=@{3127=0x80;8743=0x4d;1141=0x29;18861=6;20945=0;2786=0x16;11804=0x39;11827=0x63;11828=0x30;11833=0x0e;2259=0;6550=0x108;18245=0x2b4}[[int]$m.MetadataToken.RID]
    function Mapped($instruction){
     if($null -eq $instruction){return $null}
     $i=$oi.IndexOf($instruction)
     if($instruction.Offset -ge $start){$i+=$delta}
     return $ni[$i]
    }
    foreach($a in $oi){
     $b=Mapped $a
     if($a.OpCode.Name -ne $b.OpCode.Name){throw "Opcode $a"}
     if($a.Operand -is [Mono.Cecil.Cil.Instruction]){
      if((Mapped $a.Operand) -ne $b.Operand){throw "Branch $a"}
     }elseif("$($a.Operand)" -ne "$($b.Operand)"){throw "Operand $a"}
    }
    for($j=0;$j -lt $m.Body.ExceptionHandlers.Count;$j++){
     foreach($k in 'TryStart','TryEnd','HandlerStart','HandlerEnd'){
      if((Mapped $m.Body.ExceptionHandlers[$j].$k) -ne $v.Body.ExceptionHandlers[$j].$k){throw "Handler $k"}
     }
    }
    Write-Host $m.FullName $hooks[0].Operand.Name
   }elseif($v.RVA -ne $m.RVA){throw "Unexpected change $m"}
   $n++
  }
 }
 "Verified $n method tokens, branch targets, handlers and display hooks."
 $old.Dispose();$new.Dispose()
}finally{Pop-Location}
