using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;

namespace NJC {
 public static partial class FrenchCredits {
  // The original font is cached across language changes. Keep the text itself
  // unchanged, including indices used by the typewriter and rich-text effects.
  static class RaisedMarks {
   const string Accented="ÀÂÄÇÉÈÊËÎÏÔÖÙÛÜàâäçéèêëîïôöùûüÿ";
   const uint Offset=0xe000;
   static TMP_FontAsset current;
   static readonly Dictionary<uint,TMP_Character> originals=new Dictionary<uint,TMP_Character>();

   static void Replace(TMP_FontAsset f,uint code,TMP_Character entry){
    var rows=f.characterTable;
    int index=rows.FindIndex(c=>c.unicode==code);
    if(index<0)return;
    rows[index]=entry;
    f.characterLookupTable[code]=entry;
   }

   public static void Restore(){
    if(current){
     foreach(var pair in originals)Replace(current,pair.Key,pair.Value);
     foreach(var text in Resources.FindObjectsOfTypeAll<TMP_Text>())
      if(text && text.font==current && text.gameObject.scene.IsValid()){
       text.havePropertiesChanged=true;
       text.SetAllDirty();
      }
    }
    originals.Clear();
    current=null;
   }

   public static void Apply(TMP_FontAsset f,int language,string line){
    if(language!=10){if(current || originals.Count!=0)Restore();return;}
    if(!f || f.name!="SixtyfourTouching-Regular (Narrator, runtime)" || String.IsNullOrEmpty(line))return;
    if(current!=f){Restore();current=f;}
    // Request only the variants needed for this line. TMP can uppercase
    // a lowercase source after selecting the font.
    foreach(char c in Accented){
     if(originals.ContainsKey(c) || (line.IndexOf(c)<0 && (!Char.IsUpper(c) || line.IndexOf(Char.ToLowerInvariant(c))<0)))continue;
     uint raised=Offset+c;
     if(!f.HasCharacter(c,false,true) || !f.HasCharacter((char)raised,false,true))continue;
     var original=f.characterLookupTable[c];
     var variant=f.characterLookupTable[raised];
     if(original.glyph.metrics.horizontalAdvance!=variant.glyph.metrics.horizontalAdvance)continue;
     originals.Add(c,original);
     Replace(f,c,new TMP_Character(c,f,variant.glyph){scale=original.scale});
    }
   }
  }

  // The tallest accented capital reaches 1282/1024 em above the baseline.
  // Leave room for the previous line's cedilla, including the dark outline.
  // Keep the game's own spacing if it already exceeds this minimum.
  public static float NarrationSpacing(float original,object font,int language){
   var f=font as TMP_FontAsset;
   if(language!=10 || !f || f.name!="SixtyfourTouching-Regular (Narrator, runtime)")return original;
   var face=f.faceInfo;
   if(face.pointSize<=0)return original;
   return Mathf.Max(original,100f*(1.65f-face.lineHeight/face.pointSize));
  }

  public static void Narration(object font,int language,string line){
   try{RaisedMarks.Apply(font as TMP_FontAsset,language,line);}
   catch(Exception ex){Debug.LogWarning("NJC FR narration: "+ex.Message);}
  }
 }
}
