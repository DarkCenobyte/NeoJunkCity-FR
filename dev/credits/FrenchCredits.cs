using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
[assembly:System.Reflection.AssemblyVersion("1.0.0.0")]
namespace NJC {
 public static partial class FrenchCredits {
  const float Width=2172f, Y=-5255f;
  // Use the existing blank space between sections. The last stop and
  // every scroll speed stay unchanged, including during fast forward.
  static readonly Dictionary<string,float> shifts=new Dictionary<string,float>{
   {"Music",810f},{"Sound effects",755f},{"Sound effects (1)",755f},
   {"Side Quester Cameos",590f},{"Citizen Cameos",450f},{"Service Record Stats",230f}
  };
  const int Rows=32;
  static Transform roll, attempted;
  static RawImage image;
  static Texture2D texture;
  static Mesh mesh;
  static bool shown;
  static readonly Dictionary<RectTransform,Vector2> origins=new Dictionary<RectTransform,Vector2>();
  static readonly Color32[] colors=new Color32[(Rows+1)*2];
  static void DisposeScene(Scene scene) {
   if(roll && roll.gameObject.scene!=scene)return;
   SceneManager.sceneUnloaded-=DisposeScene;
   if(mesh)UnityEngine.Object.Destroy(mesh);
   if(texture)UnityEngine.Object.Destroy(texture);
   origins.Clear(); roll=attempted=null; image=null; mesh=null; texture=null; shown=false;
  }
  static void Build(Transform parent) {
   roll=parent; attempted=parent;
   SceneManager.sceneUnloaded+=DisposeScene;
   var music=roll.Find("Music") as RectTransform;
   var last=roll.Find("Thanks for Playing!") as RectTransform;
   if(!music || !last)return;
   var bytes=File.ReadAllBytes(Path.Combine(Application.streamingAssetsPath,"FrenchCredits.png"));
   texture=new Texture2D(2,2,TextureFormat.RGBA32,true,false);
   if(!ImageConversion.LoadImage(texture,bytes,true))throw new InvalidDataException("FrenchCredits.png");
   texture.wrapMode=TextureWrapMode.Clamp; texture.filterMode=FilterMode.Trilinear;
   texture.mipMapBias=-0.72f;
   float height=Width*texture.height/texture.width;
   foreach(Transform t in roll) {
    var r=t as RectTransform;
    if(r && shifts.ContainsKey(r.name))origins.Add(r,r.anchoredPosition);
   }
   if(origins.Count!=shifts.Count)throw new InvalidDataException("Unexpected credit layout");
   var go=new GameObject("FrenchTranslationBanner",typeof(RectTransform),typeof(CanvasRenderer),typeof(RawImage));
   go.SetActive(false);go.layer=music.gameObject.layer;
   var rect=(RectTransform)go.transform;
   rect.SetParent(roll,false);rect.sizeDelta=new Vector2(Width,height);
   rect.localPosition=new Vector3(96f,Y,music.localPosition.z);
   // The moving bridge crosses the credits. Keep just the banner legible
   // over its pylons without changing the original canvas or the scenery.
   go.AddComponent<Canvas>();
   var verts=new Vector3[colors.Length]; var uv=new Vector2[colors.Length];var indices=new int[Rows*6];
   for(int i=0;i<=Rows;i++) {
    float v=(float)i/Rows;
    for(int j=0;j<2;j++) {
     int k=i*2+j;verts[k]=new Vector3((j-.5f)*Width,(v-.5f)*height,0);uv[k]=new Vector2(j,v);
    }
    if(i==Rows)break;
    int a=i*2,b=i*6;
    indices[b]=a;indices[b+1]=a+2;indices[b+2]=a+1;
    indices[b+3]=a+1;indices[b+4]=a+2;indices[b+5]=a+3;
   }
   mesh=new Mesh();mesh.MarkDynamic();mesh.vertices=verts;mesh.uv=uv;mesh.triangles=indices;
   var graphic=go.GetComponent<RawImage>();graphic.raycastTarget=false;graphic.texture=texture;
   image=graphic;
  }
  public static void Frame(object owner,int language,object mask,float start,float end) {
   var canvas=mask as RectTransform;
   if(!canvas)return;
   if(!image) {
    if(language!=9)return;
    var parent=((Component)owner).transform.Find("Moveable");
    if(!parent || attempted==parent)return;
    try {Build(parent);}catch(Exception e){Debug.LogWarning("French credits: "+e.Message);}
    if(!image)return;
   }
   bool active=language==9;
   if(shown!=active) {
    shown=active;image.gameObject.SetActive(active);
    if(active) {
     var layer=image.GetComponent<Canvas>();
     layer.overrideSorting=true;
     var layers=SortingLayer.layers;
     layer.sortingLayerID=layers[layers.Length-1].id;
     layer.sortingOrder=32000;
    }
    foreach(var pair in origins)if(pair.Key)
     pair.Key.anchoredPosition=pair.Value-Vector2.up*(active?shifts[pair.Key.name]:0f);
   }
   if(!active)return;
   var r=image.rectTransform;var box=canvas.rect;
   // This orthographic scene also has foreground geometry writing depth.
   // Place the artwork just inside the camera's near plane. Work relative
   // to the canvas so a camera move cannot change its horizontal alignment.
   var root=canvas.GetComponent<Canvas>();
   if(root && root.worldCamera && root.worldCamera.orthographic) {
    var normal=canvas.forward;
    float unit=Vector3.Dot(normal,roll.TransformVector(Vector3.forward));
    float depth=Vector3.Dot(normal,roll.position-canvas.position);
    if(Mathf.Abs(unit)>0.000001f) {
     var pos=r.localPosition;
     pos.z=(root.worldCamera.nearClipPlane+1f-root.planeDistance-depth)/unit;
     r.localPosition=pos;
    }
   }
   var m=canvas.worldToLocalMatrix*r.localToWorldMatrix;
   float bottom=m.MultiplyPoint3x4(new Vector3(0,r.rect.yMin,0)).y;
   float top=m.MultiplyPoint3x4(new Vector3(0,r.rect.yMax,0)).y;
   // Match the game's per-vertex credit fade, even in fast forward.
   for(int i=0;i<=Rows;i++) {
    float y=Mathf.Lerp(bottom,top,(float)i/Rows);
    float v=Mathf.InverseLerp(box.yMin,box.yMax,y);
    byte alpha=(byte)Mathf.RoundToInt(255f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(start,end,v)));
    colors[i*2]=colors[i*2+1]=new Color32(255,255,255,alpha);
   }
   mesh.colors32=colors;image.canvasRenderer.SetMesh(mesh);
  }
 }
}

