using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;
using static Mono.Cecil.Cil.OpCodes;
using I = Mono.Cecil.Cil.Instruction;
using M = Mono.Cecil.MethodDefinition;
using System.Text.RegularExpressions;
using System.Text.Json;
using System.Security.Cryptography;
using System.Text;

const int FR=9;
var dir=Path.GetFullPath("../../../Neo Junk City_Data/Managed");
var backup=Path.GetFullPath("../../../NJC-FR-originaux/Assembly-CSharp.dll");
var original=File.Exists(backup)?backup:Path.Combine(dir,"Assembly-CSharp.dll");
string Hash(byte[] bytes)=>Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
if(Hash(File.ReadAllBytes(original))!="39fd23a170d3ede8ab27e4cd1d81d1fb4e056ed80bb184787d3f2300a4f2dfa2")
    throw new InvalidDataException("DLL incompatible avec la version 1.b");
if(args.Contains("--verify")) { Verify.Run(dir,original);return; }
var resolver=new DefaultAssemblyResolver();
resolver.AddSearchDirectory(dir);
var a=AssemblyDefinition.ReadAssembly(original,new ReaderParameters{AssemblyResolver=resolver});
var mod=a.MainModule;
var types=mod.GetTypes().ToArray();
M Method(string t,string n)=>types.Single(x=>x.FullName==t).Methods.Single(m=>m.Name==n);
var refs=mod.GetMemberReferences().OfType<MethodReference>().ToArray();
MethodReference Ref(string name)=>refs.First(r=>r.FullName.Contains(name));
var lang=Method("AC.Options","GetLanguage");
var eq=Ref("System.String::op_Equality(");
var changed=new HashSet<M>();
static I K(int n)=>I.Create(Ldc_I4,n);
static I S(string s)=>I.Create(Ldstr,s);
static I CallM(MethodReference m)=>I.Create(Call,m);
void Before(M m,I anchor,params I[] add){
    var il=m.Body.GetILProcessor();
    foreach(var x in add)il.InsertBefore(anchor,x);
    changed.Add(m);
}
void Head(M m,params I[] add)=>Before(m,m.Body.Instructions.First(),add);
void ReturnIfFrench(M m,OpCode getArg,params I[] value){
    Head(m,new[]{I.Create(getArg),K(FR),I.Create(Bne_Un,m.Body.Instructions.First())}.Concat(value).Append(I.Create(Ret)).ToArray());
}
void GrowLimit(M m){
    var x=m.Body.Instructions.Single(i=>i.OpCode==Ldc_I4_S&&(sbyte)i.Operand==FR);
    x.Operand=(sbyte)(FR+1); changed.Add(m);
}
void AddString(M m,I anchor,string s){
    Before(m,anchor,I.Create(Dup),K(FR),S(s),I.Create(Stelem_Ref));
}
void Choice(M m,I x,string french){
    // Keep the original instruction as the branch target, even for switch arms.
    var original=S((string)x.Operand); var next=x.Next;
    x.OpCode=Call; x.Operand=lang;
    Before(m,next,K(FR),I.Create(Bne_Un,original),S(french),I.Create(Br,next),original);
}
var menu=Method("LanguageButton","SetACLanguage");
// Rejoin the native check and AC.Options.SetLanguage (saves the current profile and notifies listeners).
var check=menu.Body.Instructions.Single(i=>i.Operand is MethodReference r&&r.Name=="get_options");
Head(menu,I.Create(Ldarg_0),I.Create(Ldfld,menu.DeclaringType.Fields.Single(f=>f.Name=="customLanguageIndex")),
    K(FR),I.Create(Bne_Un,menu.Body.Instructions.First()),K(FR),I.Create(Stloc_0),I.Create(Br,check));

var emails=Method("EmailManager",".cctor");
GrowLimit(emails);
AddString(emails,emails.Body.Instructions.Single(i=>i.OpCode==Stsfld&&i.Operand is FieldReference f&&f.Name=="LanguageEmailFiles"),"EmailData_FR.txt");

foreach(var (type,name) in new[]{("WarJournal","LoadTranslationsForCurrentLanguage"),("EnemyScanLocalization","EnsureCache")}){
    ReturnIfFrench(Method(type,"GetTranslationFileName"),Ldarg_0,S("French"));
    var m=Method(type,name);
    var load=m.Body.Instructions.Single(i=>i.Operand is MethodReference r&&r.FullName.Contains("Resources::Load<UnityEngine.TextAsset>"));
    var parse=m.Body.Instructions.Single(i=>i.Operand is MethodReference r&&r.FullName.Contains("JsonUtility::FromJson<WarJournalTranslationFile>"));
    var missing=I.Create(Pop);
    // The resource path is already on the stack. Leave the original loader in place for all other languages.
    Before(m,load,CallM(lang),K(FR),I.Create(Bne_Un,load),I.Create(Pop),
        CallM(Ref("Application::get_streamingAssetsPath(")),S("French.json"),CallM(Ref("Path::Combine(System.String,System.String)")),
        I.Create(Dup),CallM(Ref("File::Exists(System.String)")),I.Create(Brfalse,missing),
        CallM(Ref("File::ReadAllText(System.String)")),I.Create(Br,parse),missing,I.Create(Ret));
}
// Reuse each English style at its point of selection. Never redirect the
// actual language, change notifications, translated strings or profile data.
foreach(var (type,name,index) in new[]{
    ("DynamicFontLanguage","ResolveFontLanguageIndex",0),
    ("LocalizedTextSizeGroup","AppliesTo",0),
    ("JuiceFontSet","FontForLanguage",0),
    ("ProfileNameFontLanguage","TryGetEntryFont",0),
    ("ProfileNameFontLanguage","ApplyFontToText",1),
    ("RaceJuice","IsFutileLanguage",0),
    ("ShootoutJuice","IsFutileLanguage",0)
}){
    var m=Method(type,name);
    var p=m.Parameters[index];
    if(p.ParameterType.MetadataType!=MetadataType.Int32) throw new InvalidDataException(m.FullName);
    Head(m,I.Create(Ldarg,p),K(FR),I.Create(Bne_Un,m.Body.Instructions.First()),K(0),I.Create(Starg,p));
}
ReturnIfFrench(Method("ProfileNameLanguages","UsesCaseToggle"),Ldarg_0,K(1));
// PopulateVSyncDropdown replaces the serialized options on enable and on
// language changes. Only the captions depend on the language, not their indices.
foreach(var (name,caption) in VideoOptions.Labels)
    ReturnIfFrench(Method(VideoOptions.UI,name),Ldarg_1,S(caption));

// The first-run keyboard is built outside AC's menu translation system.
// ApplyLook also runs when the cached keyboard is reopened in another language.
var keyboardWords=new Dictionary<string,string>{
    ["ENTER PROFILE NAME"]="SAISIS UN NOM DE PROFIL", ["Done"]="Valider",
    ["Space"]="Espace", ["Backspace"]="Effacer", ["Quit"]="Annuler"
};
foreach(var name in new[]{"BuildRuntimeUi","ApplyLook"}){
    var m=Method("ProfileLetterKeyboard",name);
    foreach(var (en,fr) in keyboardWords){
        var label=m.Body.Instructions.Single(i=>i.OpCode==Ldstr&&(string)i.Operand==en);
        Choice(m,label,fr);
    }
}
// The digital menu passes both an internal element identifier and a display
// fallback, sometimes with identical spelling. Translate only the fallback.
var profileWords=new Dictionary<string,string>(keyboardWords){
    ["Profiles"]="Profils", ["New profile"]="Nouveau profil", ["Back"]="Retour",
    ["Current"]="Profil actuel", ["Switch"]="Changer", ["Rename"]="Renommer",
    ["Delete"]="Supprimer", ["Cancel"]="Annuler", ["Create"]="Créer",
    ["Switch profile?"]="Changer de profil\u00a0?", ["Delete profile?"]="Supprimer le profil\u00a0?",
    ["Create new profile"]="Créer un profil", ["Name already in use"]="Nom déjà utilisé",
    ["Max Amount of Profiles made. Remove a Profile to continue."]="Nombre maximal de profils atteint. Supprime un profil pour continuer."
};
foreach(var name in new[]{"Text","Word","Line"}){
    var m=Method("ProfilesMenuFx",name);
    var fallback=m.Parameters.Last();
    var first=m.Body.Instructions.First();
    Head(m,CallM(lang),K(FR),I.Create(Bne_Un,first));
    foreach(var (en,fr) in profileWords){
        var next=I.Create(Nop);
        Before(m,first,I.Create(Ldarg,fallback),S(en),CallM(eq),I.Create(Brfalse,next),
            S(fr),I.Create(Starg,fallback),I.Create(Br,first),next);
    }
}
// The RenameProfile prefab has no CustomUIText on its title or placeholder.
// Only touch the exact stock labels, never the editable field or profile data.
// Restore the stock label if a cached canvas is reopened in an official language.
{
    var m=Method("AC.EventManager","Call_OnMenuTurnOn");
    var first=m.Body.Instructions.First();
    var canvas=Method("AC.Menu","get_RuntimeCanvas");
    var title=canvas.DeclaringType.Fields.Single(f=>f.Name=="title");
    var getText=(MethodReference)Method("ProfileLetterKeyboard","ApplyLook").Body.Instructions
        .First(i=>i.Operand is MethodReference r&&r.FullName.Contains("Component::GetComponent<TMPro.TMP_Text>")).Operand;
    var present=Ref("UnityEngine.Object::op_Implicit(");
    var start=I.Create(Ldarg_1);
    Head(m,I.Create(Ldarg_1),CallM(present),I.Create(Brfalse,first),
        I.Create(Ldarg_1),I.Create(Ldfld,title),S("FirstRenameProfile"),CallM(eq),I.Create(Brtrue,start),
        I.Create(Ldarg_1),I.Create(Ldfld,title),S("CreateProfileMenu"),CallM(eq),I.Create(Brfalse,first),
        start,CallM(canvas),CallM(present),I.Create(Brfalse,first));
    foreach(var (path,en,fr) in new[]{
        ("Panel/Nrew Profile","New Profile","Nouveau profil"),
        ("Panel/InputField (TMP)/Text Area/Placeholder","INPUT PROFILE NAME","NOM DU PROFIL"),
        ("Panel/btnNew/Text (TMP)","Create","Créer"),
        ("Panel/btnBack/Text (TMP)","Back","Retour")
    }){
        var skip=I.Create(Pop);var done=I.Create(Nop);var restore=I.Create(Dup);
        var write=I.Create(Callvirt,Ref("TMPro.TMP_Text::set_text("));
        Before(m,first,I.Create(Ldarg_1),CallM(canvas),I.Create(Callvirt,Ref("UnityEngine.Component::get_transform(")),
            S(path),I.Create(Callvirt,Ref("UnityEngine.Transform::Find(")),I.Create(Dup),CallM(present),I.Create(Brfalse,skip),
            I.Create(Callvirt,getText),I.Create(Dup),CallM(present),I.Create(Brfalse,skip),
            CallM(lang),K(FR),I.Create(Bne_Un,restore),
            I.Create(Dup),I.Create(Callvirt,Ref("TMPro.TMP_Text::get_text(")),S(en),CallM(eq),I.Create(Brfalse,skip),S(fr),I.Create(Br,write),
            restore,I.Create(Callvirt,Ref("TMPro.TMP_Text::get_text(")),S(fr),CallM(eq),I.Create(Brfalse,skip),S(en),
            write,I.Create(Br,done),skip,done);
    }
}
var steam=Method("DetectSteamLanguage","DetectLanguage");
// A profile that has explicitly selected French must survive a later Steam detection.
Head(steam,CallM(lang),K(FR),I.Create(Bne_Un,steam.Body.Instructions.First()),I.Create(Ret));

GrowLimit(Method("JuiceText","get_Language"));
GrowLimit(Method("InputNameLocalization","get_LanguageIndex"));
GrowLimit(Method("InputNameLocalization","TryGetDisplayName"));
var controls=JsonSerializer.Deserialize<Dictionary<string,string>>(File.ReadAllText("controls.json"));
// Add articles only in the sentence that uses the binding. Keep the original
// remapped input when no special wording is needed (e.g. controller button A).
{
    var m=Method("OverworldTutorial","GetActivateLabel");
    var same=Ref("System.String::Equals(System.String,System.String,System.StringComparison)");
    var names=new Dictionary<string,string>{
        ["LMB"]="le bouton gauche de la souris", ["Clic G"]="le bouton gauche de la souris",
        ["RMB"]="le bouton droit de la souris", ["Clic D"]="le bouton droit de la souris",
        ["MMB"]="le bouton central de la souris", ["Clic milieu"]="le bouton central de la souris",
        ["Molette"]="la molette", ["Espace"]="la barre d'espace"
    };
    foreach(var (en,fr) in controls.Where(p=>p.Key.Contains("Mouse Button"))){
        names[en]=names[fr]="le "+fr.ToLowerInvariant();
    }
    var route=CallM(lang);
    var done=I.Create(Ret);
    foreach(var ret in m.Body.Instructions.Where(x=>x.OpCode==Ret).ToArray()){
        ret.OpCode=Br;ret.Operand=route;
    }
    m.Body.Instructions.Add(route);
    m.Body.Instructions.Add(done);
    Before(m,done,K(FR),I.Create(Bne_Un,done));
    foreach(var (key,value) in names){
        var next=I.Create(Nop);
        Before(m,done,I.Create(Dup),S(key),K((int)StringComparison.OrdinalIgnoreCase),CallM(same),
            I.Create(Brfalse,next),I.Create(Pop),S(value),I.Create(Ret),next);
    }
}
foreach(var name in new[]{"GetLong","GetShort"}){
    var m=Method("InputNameLocalization/Entry",name);
    var first=m.Body.Instructions.First();
    Head(m,I.Create(Ldarg_1),K(FR),I.Create(Bne_Un,first),I.Create(Ldarg_0),K(0),CallM(m));
    foreach(var (key,value) in controls){
        var other=I.Create(Nop);
        Before(m,first,I.Create(Dup),S(key),CallM(eq),I.Create(Brfalse,other),I.Create(Pop),S(value),I.Create(Ret),other);
    }
    Before(m,first,I.Create(Ret));
}
var tables=File.ReadAllLines("tables.fr");
int row=0;
var pairs=new List<string[]>();
foreach(var type in new[]{"NJCControlMapperLanguageData","JuiceText","NJC.Saves.CloudSaveMessages"}){
    var m=Method(type,".cctor");
    foreach(var x in m.Body.Instructions.Where(i=>i.OpCode==Newarr&&i.Operand.ToString()=="System.String"&&i.Previous.OpCode==Ldc_I4_S&&(sbyte)i.Previous.Operand==FR).ToArray()){
        var en=(string)x.Next.Next.Next.Operand;
        var fr=tables[row++].Replace("COEUR","CŒUR");
        string Placeholders(string s)=>string.Join(",",Regex.Matches(s,@"\{\d+\}").Select(y=>y.Value).Order());
        if(Placeholders(en)!=Placeholders(fr)) throw new Exception(en+" / "+fr);
        pairs.Add(new[]{en,fr});
        x.Previous.Operand=(sbyte)(FR+1);
        var end=x.Next;
        // Some arrays omit null translations. Only consume stores to this inner array.
        while(end.OpCode==Dup&&end.Next.OpCode.Code>=Code.Ldc_I4_0&&end.Next.OpCode.Code<=Code.Ldc_I4_8&&end.Next.Next.Next.OpCode==Stelem_Ref)
            end=end.Next.Next.Next.Next;
        AddString(m,end,fr);
    }
}
if(row!=tables.Length) throw new Exception("Array count "+row);
File.WriteAllLines("review-tables.txt",pairs.Select(p=>string.Join(" | ",p)));
// Match stock message fragments locally. Only hashes and translations live in the repository.
var texts=JsonSerializer.Deserialize<Dictionary<string,string>>(File.ReadAllText("messages.fr.json"));
var used=new HashSet<string>();
var methods=File.ReadAllLines("methods.txt").ToHashSet();
foreach(var t in types)
foreach(var m in t.Methods.Where(m=>methods.Contains(t.Name+"."+m.Name)&&m.HasBody)){
    foreach(var x in m.Body.Instructions.Where(i=>i.OpCode==Ldstr).ToArray()){
        var en=(string)x.Operand;
        var key=Hash(Encoding.UTF8.GetBytes(en));
        if(!texts.TryGetValue(key,out var fr))continue;
        if(en=="!"&&t.Name is not ("RewardManager" or "RatStealAbility" or "ItemCollect"))continue;
        used.Add(key);Choice(m,x,fr);
    }
}
if(texts.Keys.Except(used).Any())throw new Exception("Unmatched: "+string.Join(" / ",texts.Keys.Except(used)));
// The native two-item suffix only runs for explicitly enumerated languages.
var pickup=Method("ItemCollect","BuildPickupMessage_Hardcoded");
var two=pickup.Body.Instructions.Single(i=>i.Offset==0xdb);
var targets=(I[])two.Operand;
two.Operand=targets.Append(targets[0]).ToArray();
foreach(var m in changed){m.Body.SimplifyMacros();m.Body.OptimizeMacros();}
Directory.CreateDirectory("out/Managed");
var dest="intermediate.dll";
var plan=changed.OrderBy(m=>m.MetadataToken.RID).Select(m=>new {
    name=m.FullName, rid=m.MetadataToken.RID, locals=m.Body.LocalVarToken.ToUInt32(),
    refs=m.Body.Instructions.Where(i=>i.Operand is IMetadataTokenProvider && i.OpCode.OperandType is OperandType.InlineMethod or OperandType.InlineField or OperandType.InlineType or OperandType.InlineTok or OperandType.InlineSig)
        .Select(i=>new {pos=i.Offset+i.OpCode.Size,token=((IMetadataTokenProvider)i.Operand).MetadataToken.ToUInt32()}).ToArray(),
    strings=m.Body.Instructions.Where(i=>i.OpCode==Ldstr).Select(i=>new {pos=i.Offset+i.OpCode.Size,text=(string)i.Operand}).ToArray(),
    catches=m.Body.ExceptionHandlers.Select(e=>e.CatchType?.MetadataToken.ToUInt32()??0).ToArray(),
    method=m
}).ToArray();
a.Write(dest,new WriterParameters{DeterministicMvid=true,Timestamp=0});
File.WriteAllText("plan.json",JsonSerializer.Serialize(plan.Select(p=>new {p.name,p.rid,p.locals,p.refs,p.strings,p.catches,newRid=p.method.MetadataToken.RID})));
using var checkAsm=AssemblyDefinition.ReadAssembly(dest);
foreach(var m in checkAsm.MainModule.GetTypes().SelectMany(t=>t.Methods).Where(m=>m.HasBody)){
    foreach(var i in m.Body.Instructions){
        if(i.OpCode.OperandType is OperandType.ShortInlineBrTarget or OperandType.InlineBrTarget && i.Operand is not I)throw new Exception(m.FullName);
        if(i.Operand is I[] cases&&cases.Any(x=>x==null))throw new Exception(m.FullName);
    }
}
Console.WriteLine($"{changed.Count} methods, {row} table entries, {used.Count} message fragments, {controls.Count} control labels.");

static class VideoOptions {
    public const string UI="AC.Downloads.GraphicOptions.GraphicOptionsUI";
    public static readonly (string Name,string Caption)[] Labels={
        ("GetVSyncOption_DontSync","Désactivée"),
        ("GetVSyncOption_EveryVBlank","À chaque cycle"),
        ("GetVSyncOption_EverySecondV","Un cycle sur deux")
    };
}

