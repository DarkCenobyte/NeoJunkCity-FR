using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using Object = UnityEngine.Object;

namespace NJC {
 public static partial class FrenchCredits {
  // FutilePro_TMP uses a strongly negative SDF dilation for its pixel lettering.
  // TMP copies that preset onto fallback atlases, where it erases thin glyphs.
  // Keep the game's primary material and TMP's shared fallback cache untouched.
  static class FrenchGlyphs {
   const string Width="_FaceDilate";
   sealed class Entry {public Material original,copy;}
   static readonly Dictionary<TMP_SubMeshUI,Entry> edits=new Dictionary<TMP_SubMeshUI,Entry>();
   static bool active;
   static void Release(TMP_SubMeshUI part,Entry item){
    if(part && part.sharedMaterial==item.copy && item.original)part.sharedMaterial=item.original;
    if(item.copy)Object.Destroy(item.copy);
    edits.Remove(part);
   }
   static void Apply(TMP_SubMeshUI part,TextMeshProUGUI text){
    Entry item;
    if(edits.TryGetValue(part,out item)){
     if(text.font && text.font.name=="FutilePro_TMP" && part.fallbackMaterial==item.original &&
        (part.sharedMaterial==item.copy || part.sharedMaterial==item.original)){
      if(part.sharedMaterial!=item.copy)part.sharedMaterial=item.copy;
      return;
     }
     Release(part,item);
    }
    if(!text.font || text.font.name!="FutilePro_TMP" || !part.fontAsset || part.fontAsset==text.font)return;
    var original=part.sharedMaterial;
    if(!original || original!=part.fallbackMaterial || !original.HasProperty(Width) || original.GetFloat(Width)>-0.8f)return;
    var copy=new Material(original);
    copy.name=original.name+" (FR)";
    copy.hideFlags=HideFlags.HideAndDontSave;
    copy.SetFloat(Width,0f);
    edits.Add(part,new Entry{original=original,copy=copy});
    part.sharedMaterial=copy;
   }
   static void Changed(Object obj){
    var text=obj as TextMeshProUGUI;
    if(!active || !text || !text.gameObject.scene.IsValid())return;
    if(edits.Count==0 && (!text.font || text.font.name!="FutilePro_TMP"))return;
    try {
     var tr=text.transform;
     for(int i=0;i<tr.childCount;i++){
      var part=tr.GetChild(i).GetComponent<TMP_SubMeshUI>();
      if(part)Apply(part,text);
     }
    }catch(Exception ex){Debug.LogWarning("NJC FR glyphs: "+ex.Message);}
   }
   // Called only on language changes and scene refreshes. Subsequent text,
   // including dynamically instantiated labels, is handled by TMP events.
   public static void Refresh(bool enable){
    if(enable!=active){
     active=enable;
     if(active)TMPro_EventManager.TEXT_CHANGED_EVENT.Add(Changed);
     else TMPro_EventManager.TEXT_CHANGED_EVENT.Remove(Changed);
    }
    foreach(var pair in new List<KeyValuePair<TMP_SubMeshUI,Entry>>(edits))
     if(!active || !pair.Key)Release(pair.Key,pair.Value);
    if(!active)return;
    foreach(var part in Resources.FindObjectsOfTypeAll<TMP_SubMeshUI>()){
     if(!part || !part.gameObject.scene.IsValid() || !part.transform.parent)continue;
     var text=part.transform.parent.GetComponent<TextMeshProUGUI>();
     if(text)Apply(part,text);
    }
   }
  }
 }
}
