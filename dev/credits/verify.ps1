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
   if($m.MetadataToken.RID -eq 1085){
    $call=$v.Body.Instructions[8].Operand.Resolve()
    if($call.FullName -ne 'System.Void NJC.FrenchCredits::Frame(System.Object,System.Int32,System.Object,System.Single,System.Single)'){throw 'Missing credit function'}
    if($v.Body.Instructions[1].Operand.FullName -ne 'System.Int32 AC.Options::GetLanguage()'){throw 'Language hook'}
   }elseif($m.MetadataToken.RID -eq 0x000007dd){
    if($m.FullName -ne 'System.String FailState_SO::GetFailStateText(System.Int32)'){throw 'FailState getter'}
    $i=$v.Body.Instructions
    if(($i[0..19].OpCode.Name -join ' ') -ne 'ldarg.1 ldc.i4.s bne.un.s call dup call brfalse.s ldarg.0 ldfld callvirt dup brfalse.s ldnull ldarg.1 callvirt dup call brtrue.s ret pop'){throw 'FailState prefix'}
    if($i[1].Operand -ne 10 -or $i[2].Operand -ne $i[20]){throw 'FailState language'}
    foreach($j in 6,11,17){if($i[$j].Operand -ne $i[19]){throw 'FailState fallback'}}
    if(($i[3,5,8,9,14,16].Operand.Name -join ' ') -ne 'get_speechManager op_Implicit EnglishLineID GetLine GetTranslation IsNullOrEmpty'){throw 'FailState references'}
    foreach($j in 3,5,8,9,14,16){if(!$i[$j].Operand.Resolve()){throw 'FailState resolution'}}
    if($i.Count -ne 20+$m.Body.Instructions.Count){throw 'FailState length'}
    for($j=0;$j -lt $m.Body.Instructions.Count;$j++){
     $a=$m.Body.Instructions[$j];$b=$i[$j+20]
     if($a.OpCode.Name -ne $b.OpCode.Name){throw "FailState opcode $a"}
     if($a.Operand -is [Mono.Cecil.Cil.Instruction] -or $a.Operand -is [Mono.Cecil.Cil.Instruction[]]){
      foreach($k in 0..(@($a.Operand).Count-1)){
       if($i[20+$m.Body.Instructions.IndexOf(@($a.Operand)[$k])] -ne @($b.Operand)[$k]){throw "FailState target $a"}
      }
     }elseif("$($a.Operand)" -ne "$($b.Operand)"){throw "FailState operand $a"}
    }
    Write-Host 'Verified French defeat lookup and original language paths.'
   }elseif($m.MetadataToken.RID -in 3158,9164,1154,19339,21423,2813,12271,12294,12295,12300,2286,6968,18723,4118,4120,18189,18303){
    $hooks=@($v.Body.Instructions|Where-Object {$_.OpCode.Name -eq 'call' -and $_.Operand.DeclaringType.FullName -eq 'NJC.FrenchCredits'})
    if($hooks.Count -ne 1 -or !$hooks[0].Operand.Resolve()){throw "Missing hook $m"}
    $expected=@{18189='Notification';18303='Notification';4118='RetryPanel';4120='RetryLine';3158='NarrationSpacing';9164='Narration';2286='Artwork';6968='Victory';18723='Victory'}[[int]$m.MetadataToken.RID]
    if($expected -and $hooks[0].Operand.Name -ne $expected){throw "Incorrect graphic hook $m"}
    $oi=$m.Body.Instructions;$ni=$v.Body.Instructions
    $delta=$ni.Count-$oi.Count
    $start=@{18189=0x45;18303=0x45;4118=0x1c0;4120=0x8b;3158=0x80;9164=0x4d;1154=0x29;19339=6;21423=0;2813=0x16;12271=0x39;12294=0x63;12295=0x30;12300=0x0e;2286=0;6968=0x120;18723=0x2b4}[[int]$m.MetadataToken.RID]
    if($expected -eq 'Notification'){
     $j=$ni.IndexOf($hooks[0])
     if($m.Name -ne 'DisplayText' -or $delta -ne 4 -or $ni[$j-3].Offset -ne $start -or $ni[$j-2].Operand.Name -ne 'MessageTextID' -or $ni[$j-1].OpCode.Name -ne 'ldloc.0' -or $ni[$j+1].OpCode.Name -ne 'ret'){throw "Notification fallback $m"}
    }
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
