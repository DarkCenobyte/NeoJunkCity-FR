using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.TextCore;
using Object = UnityEngine.Object;

namespace NJC {
 public static partial class FrenchCredits {
  // FutilePro_TMP uses a strongly negative SDF dilation for its pixel lettering.
  // TMP copies that preset onto fallback atlases, where it erases thin glyphs.
  // Keep the game's primary material and TMP's shared fallback cache untouched.
  static class FrenchGlyphs {
   // The two static 1.b bitmap atlases have the same glyphs and the same
   // unused upper-right rectangle. The O/o and E/e share a stem as in Æ/æ.
   // Each guillemet repeats the native chevron with a one-pixel gap.
   // Rows run from the top of the glyph down to its baseline.
   sealed class Mark {
    public readonly char code;
    public readonly int top;
    public readonly string[] rows;
    public Mark(char c,int bearing,string pattern){
     code=c;top=bearing;rows=pattern.Split('/');
    }
   }
   static readonly Mark[] marks={
    new Mark('Œ',9,".#############/##############/###...###...../###...###...../###...#######./###...#######./###...###...../##############/.#############"),
    new Mark('œ',8,".######.####./#############/###..###..###/###..###.####/###..###.###./###..###...../############./.######.####."),
    new Mark('«',8,"..###...###/.####..####/###...###../###...###../.####..####/..###...###"),
    new Mark('»',8,"###...###../####..####./..###...###/..###...###/####..####./###...###.."),
    new Mark('–',6,"########/########"),
    new Mark('—',6,"############/############"),
    new Mark('·',6,"###/###")
   };
   sealed class Extra {
    public readonly List<Glyph> glyphs=new List<Glyph>();
    public readonly List<TMP_Character> chars=new List<TMP_Character>();
   }
   static readonly Dictionary<TMP_FontAsset,Extra> added=new Dictionary<TMP_FontAsset,Extra>();
   static void Extend(TMP_FontAsset font){
    if(!font || (font.name!="FutilePro_TMP" && font.name!="FutilePro_TMP_Noshadow") || added.ContainsKey(font))return;
    var atlas=font.atlasTexture;
    const int x=108,y=204,w=140,h=20,pad=4;
    if(!atlas || atlas.width!=256 || atlas.height!=256 || atlas.format!=TextureFormat.Alpha8 ||
       font.atlasPadding!=pad || font.atlasPopulationMode!=AtlasPopulationMode.Static)return;
    uint next=1;
    foreach(var g in font.glyphTable){
     var r=g.glyphRect;
     if(g.atlasIndex==0 && r.x+r.width+pad>x && r.x-pad<x+w && r.y+r.height+pad>y && r.y-pad<y+h)return;
     next=Math.Max(next,g.index+1);
    }
    var extra=new Extra();
    var pixels=new byte[w*h];
    int left=pad;
    foreach(var mark in marks){
     if(font.characterTable.Exists(c=>c.unicode==mark.code))continue;
     int gw=mark.rows[0].Length,gh=mark.rows.Length;
     if(left+gw+pad>w || gh+2*pad>h)throw new InvalidOperationException("FutilePro atlas bounds");
     for(int i=0;i<gh;i++)
      for(int j=0;j<gw;j++)
       if(mark.rows[i][j]=='#')pixels[(pad+gh-1-i)*w+left+j]=255;
     var glyph=new Glyph(next++,new GlyphMetrics(gw,gh,0,mark.top,gw+1),
                         new GlyphRect(x+left,y+pad,gw,gh),1,0);
     extra.glyphs.Add(glyph);
     extra.chars.Add(new TMP_Character(mark.code,font,glyph));
     left+=gw+2*pad;
    }
    if(extra.chars.Count==0)return;
    // The game's atlas is GPU-only. Upload just the empty rectangle. Do not
    // replace its texture, material, dimensions, filtering or existing pixels.
    var tile=new Texture2D(w,h,TextureFormat.Alpha8,false,true);
    try{
     tile.LoadRawTextureData(pixels);
     tile.Apply(false,false);
     Graphics.CopyTexture(tile,0,0,0,0,w,h,atlas,0,0,x,y);
    }finally{Object.Destroy(tile);}
    added.Add(font,extra);
    font.glyphTable.AddRange(extra.glyphs);
    font.characterTable.AddRange(extra.chars);
    font.ReadFontAssetDefinition();
   }
   static void RefreshBitmaps(bool enable){
    var changed=new HashSet<TMP_FontAsset>();
    foreach(var pair in new List<KeyValuePair<TMP_FontAsset,Extra>>(added)){
     var font=pair.Key;
     if(!font){added.Remove(font);continue;}
     if(enable)continue;
     // Remove the mappings when returning to an official language. Unmapped
     // pixels are unreachable and are discarded when Unity unloads the atlas.
     foreach(var c in pair.Value.chars)font.characterTable.Remove(c);
     foreach(var g in pair.Value.glyphs)font.glyphTable.Remove(g);
     font.ReadFontAssetDefinition();
     added.Remove(font);
     changed.Add(font);
    }
    if(enable)foreach(var font in Resources.FindObjectsOfTypeAll<TMP_FontAsset>()){
     if(!font || added.ContainsKey(font))continue;
     try{Extend(font);if(added.ContainsKey(font))changed.Add(font);}
     catch(Exception ex){Debug.LogWarning("NJC FR bitmap "+font.name+": "+ex.Message);}
    }
    if(changed.Count!=0)foreach(var text in Resources.FindObjectsOfTypeAll<TMP_Text>()){
     if(!text || !text.gameObject.scene.IsValid() || !changed.Contains(text.font))continue;
     text.havePropertiesChanged=true;
     text.SetAllDirty();
    }
   }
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
    RefreshBitmaps(enable);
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
