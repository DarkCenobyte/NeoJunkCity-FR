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
   chat=new Dictionary<string,string>(),word=new Dictionary<string,string>();
  static FrenchCredits(){LoadWords();}
  static string Local(Dictionary<string,string> table,string value,int language) {
   if(language!=9 || String.IsNullOrEmpty(value))return value;
   string translated;
   return table.TryGetValue(value.Replace("\r\n","\n").Trim(),out translated)?translated:value;
  }
  public static string Speech(string value,int id,int language) {
   return id<0 || id==2460 ? Local(speech,value,language) : value;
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
   else if(String.IsNullOrEmpty(s) || !ui.TryGetValue(g.name+"|"+s.Replace("\r\n","\n").Trim(),out f) || s==f)return;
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
  public static void Refresh(int language) {
   if(!pending && language==lastLanguage && (rescan<0 || Time.frameCount<rescan))return;
   try {
    if(lastLanguage==-2)SceneManager.sceneLoaded+=Loaded;
    bool again=pending || language!=lastLanguage;
    RefreshWins(language);
    if(language!=9)RaisedMarks.Restore();
    HighwaySpacing.Refresh(language==9);
    FrenchGlyphs.Refresh(language==9);
    pending=false;lastLanguage=language;
    rescan=again && language==9 ? Time.frameCount+12 : -1;
    for(int i=saved.Count-1;i>=0;i--) {
     var entry=saved[i];
     if(!entry.g || Read(entry.g)!=entry.translated)saved.RemoveAt(i);
     else if(language!=9){Write(entry.g,entry.source);saved.RemoveAt(i);}
    }
    if(language!=9)return;
    foreach(var t in Resources.FindObjectsOfTypeAll<TMP_Text>())Translate(t);
    foreach(var t in Resources.FindObjectsOfTypeAll<Text>())Translate(t);
   } catch(Exception ex){Debug.LogWarning("NJC FR: "+ex.Message);}
  }
 }
}
