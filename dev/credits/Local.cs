using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using TMPro;
namespace NJC {
 public static partial class FrenchCredits {
  static readonly Dictionary<string,string> ui=new Dictionary<string,string>(),
   speech=new Dictionary<string,string>(),label=new Dictionary<string,string>(),
   notification=new Dictionary<string,string>(),
   chat=new Dictionary<string,string>(),word=new Dictionary<string,string>();
  static FrenchCredits(){LoadWords();}
  // Game text stays in local assets. Hash the exact lookup input, including
  // the object prefix for UI, after the same CRLF and trim rules as before.
  static class Key {
   public static string Of(string text) {
    using(var sha=System.Security.Cryptography.SHA256.Create()){
     return BitConverter.ToString(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(text))).Replace("-","").ToLowerInvariant();
    }
   }
  }
  static string Local(Dictionary<string,string> table,string value,int language) {
   if(language!=10 || String.IsNullOrEmpty(value))return value;
   string translated;
   return table.TryGetValue(Key.Of(value.Replace("\r\n","\n").Trim()),out translated)?translated:value;
  }
  public static string Speech(string value,int id,int language) {
   return id<0 || id==2460 ? Local(speech,value,language) : value;
  }
  public static string Notification(string value,int id,int language) {
   // Only the two original DisplayText fallbacks call this. In 1.C the
   // Nano-Noodles and Latte pickup actions refer to absent catalogue IDs.
   return id<0 || id==4683 || id==14476 ? Local(notification,value,language) : value;
  }
  public static string Label(string value,int id,int language) {
   // OneNoteSong/NoCover has a positive ID with no matching line in 1.b.
   // CustomUIText still gives a real catalogue translation priority if present.
   return id<0 || id==15520 ? Local(label,value,language) : value;
  }
  public static string Chat(string value,int language){return Local(chat,value,language);}
  public static string Word(string value,int language){return Local(word,value,language);}
  // Only the original, visible string is substituted. Keep action IDs, lookup keys,
  // component names and serialized values intact. Yield to later game updates.
  sealed class Replacement {
   public Graphic g;
   public string source,translated;
  }
  static readonly List<Replacement> saved=new List<Replacement>();
  static int lastLanguage=-2;
  static bool pending=true;
  static int rescan=-1;
  static void Loaded(Scene scene,LoadSceneMode mode){pending=true;}
  static string Read(Graphic g) {
   var tmp=g as TMP_Text;
   return tmp ? tmp.text : ((Text)g).text;
  }
  static void Write(Graphic g,string value) {
   var tmp=g as TMP_Text;
   if(tmp)tmp.text=value;else ((Text)g).text=value;
  }
  static void Translate(Graphic g) {
   if(!g || !g.gameObject.scene.IsValid() || !g.gameObject.scene.isLoaded)return;
   string s=Read(g),f;
   // The video menu's legacy Text is not bound to CustomUIText #4116 in 1.b.
   // Change its source only in French. DigitalListMenuFx also copies it to the glow.
   if(s=="APPLY" && g is Text && g.name=="txtApply" && g.transform.parent && g.transform.parent.name=="btnApply")
    f="APPLIQUER";
   else if(String.IsNullOrEmpty(s) || !ui.TryGetValue(Key.Of(g.name+"|"+s.Replace("\r\n","\n").Trim()),out f) || s==f)return;
   saved.Add(new Replacement {g=g,source=s,translated=f});
   Write(g,f);
  }
  // A comma descends 225 units below the baseline. Accented capitals
  // reach 1414 units above it. The original 1425-unit pitch can overlap.
  // Keep the English pitch outside French, including after a language switch.
  static class HighwaySpacing {
   static readonly Dictionary<TMP_FontAsset,float> original=new Dictionary<TMP_FontAsset,float>();
   public static void Refresh(bool french){
    foreach(var f in new List<TMP_FontAsset>(original.Keys))if(!f)original.Remove(f);
    foreach(var f in Resources.FindObjectsOfTypeAll<TMP_FontAsset>()){
     if(!f || f.name!="Electronic Highway Sign SDF")continue;
     var face=f.faceInfo;
     float height;
     if(french){
      if(original.ContainsKey(f))continue;
      original[f]=face.lineHeight;
      height=face.lineHeight+face.pointSize*0.21f;
     }else{
      if(!original.TryGetValue(f,out height))continue;
      original.Remove(f);
     }
     face.lineHeight=height;
     f.faceInfo=face;
     foreach(var text in Resources.FindObjectsOfTypeAll<TMP_Text>())
      if(text && text.font==f && text.gameObject.scene.IsValid())text.SetAllDirty();
    }
   }
  }
  // The selected message uses a single header strip, separate from the
  // subject list. Keep the original font and upper size on short titles.
  sealed class MailHeader {
   public TextMeshProUGUI label;
   public float size,min,max;
   public bool wrap,automatic;
   public Vector4 margins;
   static readonly Dictionary<TextMeshProUGUI,MailHeader> originals=new Dictionary<TextMeshProUGUI,MailHeader>();
   public static void Refresh(bool french){
    foreach(var item in new List<MailHeader>(originals.Values)){
     var t=item.label;
     if(!t){originals.Remove(t);continue;}
     if(french)continue;
     t.enableAutoSizing=false;
     t.enableWordWrapping=item.wrap;
     t.margin=item.margins;
     t.fontSizeMin=item.min;t.fontSizeMax=item.max;
     t.fontSize=item.size;
     t.enableAutoSizing=item.automatic;
     originals.Remove(t);
    }
    if(!french)return;
    foreach(var t in Resources.FindObjectsOfTypeAll<TextMeshProUGUI>()){
     if(!t || t.name!="Subject" || originals.ContainsKey(t))continue;
     var scene=t.gameObject.scene;
     var parent=t.transform.parent;
     if(!scene.IsValid() || !scene.isLoaded || !parent || parent.name!="Selected Text Canvas" ||
        !parent.parent || parent.parent.name!="emailpopup_base")continue;
     var m=t.margin;
     originals.Add(t,new MailHeader{label=t,size=t.fontSize,min=t.fontSizeMin,max=t.fontSizeMax,
      margins=m,wrap=t.enableWordWrapping,automatic=t.enableAutoSizing});
     t.fontSizeMax=t.fontSize;
     t.fontSizeMin=Mathf.Min(0.55f,t.fontSize);
     t.enableWordWrapping=false;
     t.margin=new Vector4(0.35f,m.y,0.35f,m.w);
     t.enableAutoSizing=true;
    }
   }
  }
  // Retry reuses the profile warning, but has its own one-row layout.
  // Change only this view. The shared style also drives unrelated menus.
  public static string RetryLine(string text,int language) {
   return language==10 && text=="Toute progression non sauvegardée sera perdue."
    ? "Toute progression\nnon sauvegardée sera perdue." : text;
  }
  public static void RetryPanel(object panel,bool open,int language) {
   RetryLayout.Set(panel as Component,open,language);
  }
  static class RetryLayout {
   static Component owner;
   static UnityEngine.Object original,tall;
   static System.Reflection.FieldInfo style;
   const System.Reflection.BindingFlags All=System.Reflection.BindingFlags.Instance |
    System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic;
   static void Restore() {
    if(tall){
     if(owner && original && (UnityEngine.Object)style.GetValue(owner)==tall)
      style.SetValue(owner,original);
     UnityEngine.Object.Destroy(tall);
    }
    tall=null;original=null;style=null;
   }
   public static void Set(Component panel,bool open,int language) {
    if(!open){
     if(owner==panel){Restore();owner=null;}
     return;
    }
    if(owner!=panel)Restore();
    owner=panel;
    Apply(language);
   }
   public static void Apply(int language) {
    if(!owner || language!=10){Restore();return;}
    if(tall)return;
    try {
     style=owner.GetType().BaseType.BaseType.GetField("<Style>k__BackingField",All);
     if(style==null)return;
     original=style.GetValue(owner) as UnityEngine.Object;
     if(!original)return;
     var height=original.GetType().GetField("rowHeight",All);
     if(height==null)return;
     tall=UnityEngine.Object.Instantiate(original);
     height.SetValue(tall,Mathf.Max(41f,(float)height.GetValue(original)));
     style.SetValue(owner,tall);
    }catch(Exception e){Restore();Debug.LogWarning("NJC FR / Retry: "+e.Message);}
   }
  }
  public static void Refresh(int language) {
   if(!pending && language==lastLanguage && (rescan<0 || Time.frameCount<rescan))return;
   try {
    if(lastLanguage==-2)SceneManager.sceneLoaded+=Loaded;
    bool again=pending || language!=lastLanguage;
    RefreshWins(language);
    if(language!=10)RaisedMarks.Restore();
    HighwaySpacing.Refresh(language==10);
    FrenchGlyphs.Refresh(language==10);
    MailHeader.Refresh(language==10);
    RetryLayout.Apply(language);
    pending=false;lastLanguage=language;
    rescan=again && language==10 ? Time.frameCount+12 : -1;
    for(int i=saved.Count-1;i>=0;i--) {
     var entry=saved[i];
     if(!entry.g || Read(entry.g)!=entry.translated)saved.RemoveAt(i);
     else if(language!=10){Write(entry.g,entry.source);saved.RemoveAt(i);}
    }
    if(language!=10)return;
    foreach(var t in Resources.FindObjectsOfTypeAll<TMP_Text>())Translate(t);
    foreach(var t in Resources.FindObjectsOfTypeAll<Text>())Translate(t);
   } catch(Exception ex){Debug.LogWarning("NJC FR: "+ex.Message);}
  }
 }
}
