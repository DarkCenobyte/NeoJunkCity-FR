using System;
using System.IO;
using System.Collections.Generic;
using System.Reflection;
using System.Security.Cryptography;
using UnityEngine;

namespace NJC {
 public static partial class FrenchCredits {
  // Only changed pixel runs are embedded. The artwork remains in the game's .resS files.
  sealed class Art {
   internal string file,sha;
   internal long at;
   internal int w,h,channels;
   internal byte[] runs;
  }
  static Dictionary<string,Art> art;
  static readonly Dictionary<Sprite,Sprite> localized=new Dictionary<Sprite,Sprite>();
  static readonly HashSet<string> badArt=new HashSet<string>();
  static FieldInfo tableField,graphicField;
  static void LoadArt(){
   var map=new Dictionary<string,Art>(StringComparer.Ordinal);
   using(var reader=new BinaryReader(typeof(FrenchCredits).Assembly.GetManifestResourceStream("NJC.Pixels"))){
    if(reader.ReadInt32()!=1)throw new InvalidDataException("Pixels");
    int count=reader.ReadInt32();
    while(count-->0){
     string key=reader.ReadString();
     map.Add(key,new Art{file=reader.ReadString(),sha=reader.ReadString(),at=reader.ReadInt64(),w=reader.ReadInt32(),h=reader.ReadInt32(),channels=reader.ReadInt32(),runs=reader.ReadBytes(reader.ReadInt32())});
    }
   }
   art=map;
  }
  static Sprite BuildSprite(Sprite source,Art a){
   Sprite found;
   if(localized.TryGetValue(source,out found)&&found)return found;
   Rect rect=source.rect;
   if(rect.width!=a.w||rect.height!=a.h)throw new InvalidDataException("Dimensions "+source.name);
   byte[] raw;
   using(var stream=File.OpenRead(Path.Combine(Application.dataPath,a.file)))
   using(var r=new BinaryReader(stream)){
    stream.Seek(a.at,SeekOrigin.Begin);
    raw=r.ReadBytes(a.w*a.h*a.channels);
   }
   using(var hash=SHA256.Create())
    if(BitConverter.ToString(hash.ComputeHash(raw))!=a.sha)throw new InvalidDataException("Source "+source.name);
   byte[] pixels=raw;
   if(a.channels==3){
    pixels=new byte[a.w*a.h*4];
    for(int j=0,i=0;j<raw.Length;j+=3,i+=4){
     pixels[i]=raw[j];pixels[i+1]=raw[j+1];pixels[i+2]=raw[j+2];pixels[i+3]=255;
    }
   }
   using(var r=new BinaryReader(new MemoryStream(a.runs,false))){
    while(r.BaseStream.Position<r.BaseStream.Length){
     int start=r.ReadInt32(),len=r.ReadInt32();
     if(r.Read(pixels,start*4,len*4)!=len*4)throw new EndOfStreamException();
    }
   }
   var texture=new Texture2D(a.w,a.h,TextureFormat.RGBA32,false,false);
   texture.name=source.name+" (FR)";
   texture.filterMode=FilterMode.Point;
   texture.wrapModeU=source.texture.wrapModeU;
   texture.wrapModeV=source.texture.wrapModeV;
   texture.anisoLevel=source.texture.anisoLevel;
   texture.LoadRawTextureData(pixels);
   texture.Apply(false,true);
   var pivot=new Vector2(source.pivot.x/a.w,source.pivot.y/a.h);
   var sprite=Sprite.Create(texture,new Rect(0,0,a.w,a.h),pivot,source.pixelsPerUnit,0,SpriteMeshType.FullRect,source.border,false);
   sprite.name=source.name;
   int count=source.GetPhysicsShapeCount();
   if(count>0){
    var paths=new List<Vector2[]>();
    for(int i=0;i<count;i++){var path=new List<Vector2>();source.GetPhysicsShape(i,path);
     // GetPhysicsShape returns local units. OverridePhysicsShape takes texture pixels.
     for(int j=0;j<path.Count;j++)path[j]=path[j]*source.pixelsPerUnit+source.pivot;
     paths.Add(path.ToArray());}
    sprite.OverridePhysicsShape(paths);
   }
   localized[source]=sprite;
   return sprite;
  }
  // Called before GraphicTranslator.UpdateGraphics(int) selects its slot.
  // Nested GameObject selectors keep using their own native English container.
  public static void Artwork(object translator,int language){
   if(language!=9)return;
   try{
    if(tableField==null){
     tableField=translator.GetType().GetField("languageGraphics",BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic);
     graphicField=tableField.FieldType.GetElementType().GetField("graphic",BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic);
    }
    var table=tableField.GetValue(translator) as Array;
    if(table==null||table.Length==0||table.Length>9||table.GetValue(0)==null)return;
    var sprite=graphicField.GetValue(table.GetValue(0)) as Sprite;
    if(!sprite||badArt.Contains(sprite.name))return;
    if(art==null)LoadArt();
    Art a;
    if(!art.TryGetValue(sprite.name,out a))return;
    Sprite fr;
    try{fr=BuildSprite(sprite,a);}catch{badArt.Add(sprite.name);throw;}
    Type item=table.GetType().GetElementType();
    Array next=Array.CreateInstance(item,10);
    Array.Copy(table,next,table.Length);
    for(int i=table.Length;i<10;i++)next.SetValue(Activator.CreateInstance(item),i);
    graphicField.SetValue(next.GetValue(9),fr);
    tableField.SetValue(translator,next);
   }catch(Exception e){Debug.LogWarning("NJC FR image: "+e);}
  }
  static Sprite lastE;
  static Sprite FinalLetter(){
   if(lastE)return lastE;
   var german=Resources.Load<GameObject>("Victory_German");
   if(!german)return null;
   foreach(var sr in german.GetComponentsInChildren<SpriteRenderer>(true)){
    var e=sr.sprite;
    if(!e||e.name!="victorye")continue;
    // The final track was spaced for a narrow exclamation mark. Leave two pixels
    // between R and E without moving or renaming the animated transform.
    var rect=e.rect;
    var pivot=new Vector2((e.pivot.x-5f)/rect.width,e.pivot.y/rect.height);
    lastE=Sprite.Create(e.texture,rect,pivot,e.pixelsPerUnit,0,SpriteMeshType.FullRect);
    lastE.name=e.name;
    return lastE;
   }
   return null;
  }
  sealed class Win {
   public SpriteRenderer[] slots;
   public Sprite[] old,fr;
   bool applied;
   public void Show(bool french){
    if(french==applied)return;
    if(french){
     fr[7]=FinalLetter();
     if(!fr[7])return;
    }
    for(int i=5;i<8;i++)if(slots[i])slots[i].sprite=(french?fr:old)[i];
    applied=french;
   }
  }
  static readonly List<Win> wins=new List<Win>();
  static void RefreshWins(int language){
   for(int i=wins.Count-1;i>=0;i--){
    if(!wins[i].slots[0])wins.RemoveAt(i);
    else wins[i].Show(language==9);
   }
  }
  // Only alter the spawned instance. Keep all eight animation tracks, names and transforms.
  public static void Victory(object instance,int language){
   var go=instance as GameObject;
   if(!go||!go.name.StartsWith("Victory_",StringComparison.Ordinal))return;
   if(!go.name.StartsWith("Victory_English",StringComparison.Ordinal)&&!go.name.StartsWith("Victory_Container",StringComparison.Ordinal))return;
   try{
    for(int i=wins.Count-1;i>=0;i--){
     if(!wins[i].slots[0])wins.RemoveAt(i);
     else if(wins[i].slots[0].transform.IsChildOf(go.transform)){wins[i].Show(language==9);return;}
    }
    var group=go.transform.Find("VictoryGroup");
    if(!group)return;
    var w=new Win{slots=new SpriteRenderer[8],old=new Sprite[8]};
    for(int i=0;i<8;i++){
     w.slots[i]=group.Find("VICTORY!"[i].ToString()).GetComponent<SpriteRenderer>();
     w.old[i]=w.slots[i].sprite;
     if(!w.old[i]||w.old[i].name!="victory"+(i+1))return;
    }
    w.fr=(Sprite[])w.old.Clone();
    w.fr[5]=w.old[1];w.fr[6]=w.old[5];
    wins.Add(w);
    w.Show(language==9);
   }catch(Exception e){Debug.LogWarning("NJC FR victoire: "+e);}
  }
 }
}
