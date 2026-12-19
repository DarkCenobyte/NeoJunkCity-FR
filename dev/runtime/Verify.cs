using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Text.Json;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using static Mono.Cecil.Cil.OpCodes;
using I=Mono.Cecil.Cil.Instruction;
using M=Mono.Cecil.MethodDefinition;
using B=System.Reflection.BindingFlags;
using R=System.Reflection.Assembly;
using System.Collections;

static class Verify {
 const B Any=B.Static|B.Instance|B.Public|B.NonPublic;
 static void Need(bool test,string message){if(!test)throw new Exception(message);}
 static string Describe(M m)=>m.FullName+"\n"+string.Join("\n",m.Body.Variables.Select(x=>x.VariableType.FullName))+"\n"+
   string.Join("\n",m.Body.Instructions.Select(x=>x.ToString()))+"\n"+string.Join("\n",m.Body.ExceptionHandlers.Select(x=>$"{x.HandlerType} {x.TryStart} {x.TryEnd} {x.HandlerStart} {x.HandlerEnd} {x.CatchType}"));
 static void Body(M m,params I[] code){
   m.Body=new MethodBody(m);
   foreach(var i in code)m.Body.Instructions.Add(i);
 }
 static FieldDefinition Field(TypeDefinition t,string name,TypeReference kind){
   var f=new FieldDefinition(name,FieldAttributes.Static|FieldAttributes.Public,kind);t.Fields.Add(f);return f;
 }
 public static void Run(string dir,string originalPath){
  var resolver=new DefaultAssemblyResolver();resolver.AddSearchDirectory(dir);
  AssemblyDefinition Open(string p)=>AssemblyDefinition.ReadAssembly(p,new ReaderParameters{AssemblyResolver=resolver});
  using var src=Open(originalPath);
  using var output=Open("out/Managed/Assembly-CSharp.dll");
  using var intermediate=Open("intermediate.dll");
  var mod=output.MainModule;
  M Method(string type,string name)=>mod.GetType(type).Methods.Single(x=>x.Name==name);
  var entries=JsonDocument.Parse(File.ReadAllText("plan.json")).RootElement.EnumerateArray().ToDictionary(x=>x.GetProperty("rid").GetUInt32(),x=>x.GetProperty("newRid").GetUInt32());
  int same=0;
  foreach(var type in src.MainModule.GetTypes())foreach(var old in type.Methods){
    var m=(M)mod.LookupToken(old.MetadataToken);
    Need(m.FullName==old.FullName,"token mismatch "+old);
    if(!old.HasBody)continue;
    if(entries.TryGetValue(old.MetadataToken.RID,out uint id)){
      var expected=(M)intermediate.MainModule.LookupToken(new MetadataToken(TokenType.Method,id));
      Need(Describe(m)==Describe(expected),"compact IL mismatch "+m);
    } else {Need(old.RVA==m.RVA,"unexpected move "+old);same++;}
  }
  Console.WriteLine($"Validated {entries.Count} edited method bodies and {same} unchanged RVAs.");
  // Check the exact French-only redirect in the compact DLL, including selectors
  // which require live Unity objects. English and every other index fall through.
  foreach(var (type,name,index,load) in new[]{
    ("DynamicFontLanguage","ResolveFontLanguageIndex",0,Ldarg_1),
    ("LocalizedTextSizeGroup","AppliesTo",0,Ldarg_1),
    ("JuiceFontSet","FontForLanguage",0,Ldarg_1),
    ("ProfileNameFontLanguage","TryGetEntryFont",0,Ldarg_1),
    ("ProfileNameFontLanguage","ApplyFontToText",1,Ldarg_2),
    ("RaceJuice","IsFutileLanguage",0,Ldarg_0),
    ("ShootoutJuice","IsFutileLanguage",0,Ldarg_0)
  }){
    var m=Method(type,name);
    var il=m.Body.Instructions;
    Need(il[0].OpCode==load && (il[1].OpCode==Ldc_I4_S||il[1].OpCode==Ldc_I4) &&
      Convert.ToInt32(il[1].Operand)==10 && (il[2].OpCode==Bne_Un_S||il[2].OpCode==Bne_Un) &&
      il[2].Operand==il[5] && il[3].OpCode==Ldc_I4_0 &&
      (il[4].OpCode==Starg_S||il[4].OpCode==Starg) && il[4].Operand==m.Parameters[index],
      "French typography redirect "+m);
  }
  // In-memory test doubles only. Keep the native index switch, normalization,
  // optionsData assignment and lookup logic. Substitute Unity's engine getters
  // and do not permit any write to the game's preference or save directories.
  var options=mod.GetType("AC.Options");
  var manager=Field(options,"FixtureManager",mod.GetType("AC.RuntimeLanguages"));
  var saved=Field(options,"FixtureSaved",mod.TypeSystem.Boolean);
  var data=options.Fields.Single(x=>x.Name=="optionsData");
  var language=mod.GetType("AC.OptionsData").Fields.Single(x=>x.Name=="language");
  var set=Method("AC.Options","SetLanguage");
  var menu=Method("LanguageButton","SetACLanguage");
  var get=Method("AC.Options","GetLanguage");
  var marker=set.Body.Instructions.Single(i=>i.Operand is MethodReference r&&r.Name=="SavePrefs");
  marker.OpCode=Stsfld;marker.Operand=saved;
  marker.Next.OpCode=Ret;marker.Next.Operand=null;
  foreach(var i in set.Body.Instructions.Where(i=>i.Operand is MethodReference).ToArray()){
    var name=((MethodReference)i.Operand).Name;
    if(name=="get_runtimeLanguages"){i.OpCode=Ldsfld;i.Operand=manager;}
    else if(name=="op_Implicit"){i.OpCode=Nop;i.Operand=null;}
  }
  var calls=menu.Body.Instructions.Where(i=>i.Operand is MethodReference r&&r.Name=="get_options").Single();
  calls.OpCode=Ldsfld;calls.Operand=data;
  calls.Next.OpCode=Nop;calls.Next.Operand=null;
  calls.Next.Next.OpCode=Nop;calls.Next.Next.Operand=null;
  Body(get,I.Create(Ldsfld,data),I.Create(Ldfld,language),I.Create(Ret));
  var pad=Field(options,"FixturePad",mod.TypeSystem.Boolean);
  var binding=Field(options,"FixtureBinding",mod.TypeSystem.String);
  Body(Method("GameInput","get_IsControllerActive"),I.Create(Ldsfld,pad),I.Create(Ret));
  Body(Method("RewiredInputDisplay",".cctor"),I.Create(Ret));
  Body(Method("RewiredInputDisplay","GetBindingLabel"),I.Create(Ldsfld,binding),I.Create(Ret));
  // Exercise the exact language branches emitted for both keyboard paths,
  // without constructing Unity objects. Each branch leaves one label on the stack.
  var keyboardChecks=new List<(string method,string en,string fr)>();
  foreach(var name in new[]{"BuildRuntimeUi","ApplyLook"}){
   var keyboard=Method("ProfileLetterKeyboard",name);
   foreach(var (en,fr) in new[]{(Stock.Text("1dc99da1c15d85c3516d02a52dbad44cd78054348b2026b76e69f53ae5dfe6ba"),"SAISIS UN NOM DE PROFIL"),("Done","Valider"),
                              ("Space","Espace"),("Backspace","Effacer"),("Quit","Annuler")}){
    var english=keyboard.Body.Instructions.Single(i=>i.OpCode==Ldstr&&(string)i.Operand==en);
    var branch=english.Previous.Previous.Previous;
    Need((branch.OpCode==Bne_Un||branch.OpCode==Bne_Un_S)&&branch.Operand==english&&
      branch.Previous.Previous.Operand==get&&english.Previous.Operand==english.Next,"keyboard branch "+name+" "+en);
    var test=new M("TestKeyboard"+keyboardChecks.Count,MethodAttributes.Static|MethodAttributes.Public,mod.TypeSystem.String);
    options.Methods.Add(test);
    var original=I.Create(Ldstr,en);var done=I.Create(Ret);
    var k=branch.Previous;
    Need(k.OpCode==Ldc_I4_S||k.OpCode==Ldc_I4,"keyboard language literal");
    Body(test,I.Create(Call,get),I.Create(Ldc_I4,Convert.ToInt32(k.Operand)),I.Create(Bne_Un,original),
      I.Create(Ldstr,(string)branch.Next.Operand),I.Create(Br,done),original,done);
    keyboardChecks.Add((test.Name,en,fr));
   }
  }
  // Keep the generated fallback routing and substitute the unavailable Unity menu
  // lookups with a return of the actual fallback argument.
  foreach(var name in new[]{"Text","Word","Line"}){
   var m=Method("ProfilesMenuFx",name);
   var original=(I)m.Body.Instructions[2].Operand;
   original.OpCode=Ldarg;original.Operand=m.Parameters.Last();
   original.Next.OpCode=Ret;original.Next.Operand=null;
   while(m.Body.Instructions.Last()!=original.Next)m.Body.Instructions.RemoveAt(m.Body.Instructions.Count-1);
  }
  var ms=new MemoryStream();output.Write(ms);
  AssemblyLoadContext.Default.Resolving+=(_,name)=>{
    var p=Path.Combine(dir,name.Name+".dll");
    return File.Exists(p)?AssemblyLoadContext.Default.LoadFromAssemblyPath(p):null;
  };
  ms.Position=0;var asm=AssemblyLoadContext.Default.LoadFromStream(ms);
  Type T(string n)=>asm.GetType(n,true);
  object Blank(string n)=>RuntimeHelpers.GetUninitializedObject(T(n));
  object Invoke(string type,string name,object obj,params object[] p)=>T(type).GetMethods(Any).Single(x=>x.Name==name&&x.GetParameters().Length==p.Length).Invoke(obj,p);
  object Static(string type,string name,params object[] p)=>Invoke(type,name,null,p);
  void Put(string type,string name,object obj,object value)=>T(type).GetField(name,Any).SetValue(obj,value);
  // Exercise the dropdown's actual index dispatcher. Read the official labels
  // from the unmodified game's switch, including the English fallback at 8.
  var graphics=Blank(VideoOptions.UI);
  for(int option=0;option<VideoOptions.Labels.Length;option++){
   var (name,caption)=VideoOptions.Labels[option];
   var original=src.MainModule.GetType(VideoOptions.UI).Methods.Single(m=>m.Name==name);
   var choices=(I[])original.Body.Instructions.Single(x=>x.OpCode==Switch).Operand;
   var fallback=(string)original.Body.Instructions.Last(x=>x.OpCode==Ldstr).Operand;
   Need(choices.Length==7 && choices.All(x=>x.OpCode==Ldstr),"VSync switch changed");
   for(int i=0;i<=10;i++){
    string expected=i==10?caption:i>=1 && i<=7?(string)choices[i-1].Operand:fallback;
    Need((string)Invoke(VideoOptions.UI,"GetHardcodedVSyncOption",graphics,option,i)==expected,
         $"VSync option {option} for language {i}");
   }
  }
  Console.WriteLine("VSync dropdown checked for all three settings and all eleven language indices.");
  var managerObj=Blank("AC.RuntimeLanguages");
  var dynamicFont=Blank("DynamicFontLanguage");
  var sizeGroup=Blank("LocalizedTextSizeGroup");
  for(int i=0;i<=10;i++){
   int style=i==10?0:i;
   Need((int)Invoke("DynamicFontLanguage","ResolveFontLanguageIndex",dynamicFont,i)==style,"font index "+i);
   for(int group=0;group<=10;group++){
    Put("LocalizedTextSizeGroup","languageIndex",sizeGroup,group);
    Need((bool)Invoke("LocalizedTextSizeGroup","AppliesTo",sizeGroup,i)==(group==style),"size group "+group+" for "+i);
   }
   foreach(var type in new[]{"RaceJuice","ShootoutJuice"})
    Need((bool)Static(type,"IsFutileLanguage",i)==(style is 0 or 2 or 3 or 4),type+" preferred font "+i);
  }
  Console.WriteLine("Seven typography selectors checked. Font indices, size groups and race/combat preferences passed for all languages.");
  var opts=Blank("AC.OptionsData");
  var button=Blank("LanguageButton");
  var langs=(IList)Activator.CreateInstance(typeof(List<>).MakeGenericType(T("AC.Language")));
  for(int i=0;i<=10;i++){
   var l=Blank("AC.Language");Put("AC.Language","name",l,i==10?"Français":"L"+i);langs.Add(l);
  }
  Put("AC.RuntimeLanguages","languages",managerObj,langs);
  var lines=(IDictionary)Activator.CreateInstance(typeof(Dictionary<,>).MakeGenericType(typeof(int),T("AC.SpeechLine")));
  var line=Blank("AC.SpeechLine");
  Put("AC.SpeechLine","translationText",line,Enumerable.Range(1,10).Select(x=>"Traduction "+x).ToList());
  lines.Add(10,line);Put("AC.RuntimeLanguages","speechLinesDictionary",managerObj,lines);
  Put("AC.Options","optionsData",null,opts);Put("AC.Options","FixtureManager",null,managerObj);
  foreach(int i in new[]{0,1,2,3,4,5,6,7,8,10,4,0,10}){
   Put("LanguageButton","customLanguageIndex",button,i);
   Put("AC.Options","FixtureSaved",null,false);
   Invoke("LanguageButton","SetACLanguage",button);
   Need((bool)T("AC.Options").GetField("FixtureSaved",Any).GetValue(null),"SavePrefs callback missing");
   Need((int)Static("AC.Options","GetLanguage")==i,"selection "+i);
   foreach(var (isPad,key,want) in new[]{(false,"BOUTON GAUCHE DE LA SOURIS","le bouton gauche de la souris"),
      (false,"LMB","le bouton gauche de la souris"),(false,"Bouton droit de la souris","le bouton droit de la souris"),
      (false,"F","F"),(true,"A","A"),(true,"R2","R2")}){
     Put("AC.Options","FixturePad",null,isPad);
     Put("AC.Options","FixtureBinding",null,key);
     string source=(string)Static("OverworldTutorial","GetCursorControlLabel");
     string activation=(string)Static("OverworldTutorial","GetActivateLabel");
     Need(activation==(i==10?want:key),"binding "+key+" language "+i);
     var cursor=(string)Static("OverworldTutorial","BuildCursorPrompt",source,activation);
     if(i==10)Need(cursor=="Déplace le curseur avec "+(isPad?"le stick droit":"la souris")+
         ". Survole une cible et utilise "+want+" pour interagir.","cursor prompt "+cursor);
   }
   foreach(var (name,en,fr) in keyboardChecks)
     Need((string)Static("AC.Options",name)==(i==10?fr:en),"profile keyboard "+en+" language "+i);
   Need((string)Static("ProfilesMenuFx","Text","Profiles","NewButton",Stock.Text("fcf4f3f4d5f73ef8c88f1fef1b3c84d981652fd220517176bb3f7d8832b7347f"))==
        (i==10?"Nouveau profil":Stock.Text("fcf4f3f4d5f73ef8c88f1fef1b3c84d981652fd220517176bb3f7d8832b7347f")),"new profile fallback "+i);
   Need((string)Static("ProfilesMenuFx","Line",444,Stock.Text("f8f7426863e4f2ac24c58c93ec7f96949831c36ad39e304e2d899374d917e303"))==
        (i==10?"Créer un profil":Stock.Text("f8f7426863e4f2ac24c58c93ec7f96949831c36ad39e304e2d899374d917e303")),"profile title fallback "+i);
   Need((string)Invoke("ProfilesMenuFx","Word",Blank("ProfilesMenuFx"),"Backspace","Backspace")==
        (i==10?"Effacer":"Backspace"),"profile word fallback "+i);
   var tr=(string)Invoke("AC.RuntimeLanguages","GetTranslation",managerObj,"English",10,i);
   Need(tr==(i==0?"English":"Traduction "+i),"translation "+i);
   var control=(string)Static("InputNameLocalization","LocalizeDisplayName","Left Stick");
   var txt=(string)Static("JuiceText","T",Stock.Text("764a55c35afa0f4a6582a0ab6e709b6f58ad62fbbf7d8ae728b1b0c49292c2dd"));
   var prompt=(string)Static("DrivingTutorial","BuildDrivingPrompt","WASD");
   var email=((string[])T("EmailManager").GetField("LanguageEmailFiles",Any).GetValue(null))[i];
   var journal=(string)Static("WarJournal","GetTranslationFileName",i);
   Need(journal==(string)Static("EnemyScanLocalization","GetTranslationFileName",i),"journal/scan mismatch");
   if(i==10)Need(control=="Stick gauche"&&txt=="SIGNAL PERDU"&&prompt=="Utilise WASD pour conduire."&&email=="EmailData_FR.txt"&&journal=="French","French routing");
   if(i==0)Need(control=="Left Stick"&&txt==Stock.Text("764a55c35afa0f4a6582a0ab6e709b6f58ad62fbbf7d8ae728b1b0c49292c2dd")&&Stock.Is(prompt,"5dc6a5178a059057372cae1a5a6c35b14f6ef53b51f3b0205315b3357a5d12b6"),"English restore");
   Console.WriteLine($"{i} | {tr} | {control} | {txt} | {prompt} | {email} | {journal}");
  }
  foreach(int id in new[]{105,106}){
   var obj=Blank("AC.Objective");
   Put("AC.Objective","ID",obj,id);
   foreach(string field in new[]{"titleLineID","descriptionLineID"})Put("AC.Objective",field,obj,-1);
   Need((string)Invoke("AC.Objective","GetTitle",obj,10)==(id==105?"Demander des comptes à Mère":"Rendre l'anneau d'éternité"),"objective "+id);
   Need(((string)Invoke("AC.Objective","GetDescription",obj,10)).Contains(id==105?"Busters":"Edward"),"description "+id);
  }
  Need((string)Static("RaceTrackSwap","Localized",Stock.Text("a8327e71594e1d8e33e22c9cb92b599d9f552628393eb0311f0b1cc9c526f587"),-1)=="Q pour changer de morceau","track swap");
  Console.WriteLine("Objectives 105 and 106 and race prompt verified.");
  var rows=(string[][])T("JuiceText").GetField("Rows",Any).GetValue(null);
  Need(rows.All(x=>x.Length==11&&!string.IsNullOrEmpty(x[10])),"combat rows");
  var controls=T("NJCControlMapperLanguageData").GetFields(Any).Where(f=>f.IsStatic&&f.FieldType==typeof(string[])).Select(f=>(string[])f.GetValue(null)).ToArray();
  Need(controls.All(x=>x.Length==11&&!string.IsNullOrEmpty(x[10])),"control rows");
  Console.WriteLine("Profile keyboard creation, reopening and fallback labels passed for all language selections.");
  Console.WriteLine("Cursor prompts passed for mouse, remapped keyboard and controller bindings.");
  Console.WriteLine("Managed smoke test passed. Unity rendering, native saves and events are outside this test.");
 }
}
