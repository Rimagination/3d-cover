import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import * as input from 'cover-input';

const spec={...input};
const $=q=>document.querySelector(q);
const views=[...document.querySelectorAll('nav button')];
const frame=$('figure'),hint=$('#hint'),help=hint.textContent;
const aspect=PNG_WIDTH/PNG_HEIGHT;

async function decode(){
  const elem=$('#data'), data=elem.textContent.trim();
  elem.remove();
  if(!data)return null;
  const chunks=[];
  for(let i=0;i<data.length;i+=262144){
    const bin=atob(data.slice(i,i+262144)), block=new Uint8Array(bin.length);
    for(let k=0;k<bin.length;k++)block[k]=bin.charCodeAt(k);
    chunks.push(block);
  }
  const stream=new Blob(chunks).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Response(stream).arrayBuffer();
}

function save(blob,name){
  if(!blob)throw Error('无法导出，检查图像尺寸或显存。');
  const link=document.createElement('a');
  link.href=URL.createObjectURL(blob);
  link.download=name;
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),30000);
}

const text=(tag,value)=>{
  const node=document.createElement(tag);
  node.textContent=value;
  return node;
};

async function init(){
  const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
  renderer.setClearColor(spec.background??0xdceaf0);
  frame.prepend(renderer.domElement);
  renderer.domElement.setAttribute('aria-label','可旋转的三维视图');
  const world=new T.Scene(),cam=new T.OrthographicCamera();
  const orbit=new OrbitControls(cam,renderer.domElement);
  orbit.minZoom=.4;
  orbit.maxZoom=10;
  let model,draw,view=0,scheduled=false,ready=false,fast=false,exporting=false;
  const args={}, options=spec.controls??[], layers=new Map();
  const raw=await decode();
  const payload=IS_MODEL ? null : (spec.parse ? await spec.parse(raw) : raw);
  $('#caption').textContent=spec.caption??(IS_MODEL ? '加载已有 GLB。可切换角度和图层，导出当前画面或保存原模型。' :
    '场景在浏览器中生成，可导出当前画面和三维模型。');

  function paint(w,h,quality){
    renderer.setSize(w,h,false);
    if(draw)draw(w,h,view===0&&[...layers.values()].every(layer=>layer.box.checked),quality);
    else renderer.render(world,cam);
  }
  function request(){
    if(!ready||scheduled||exporting)return;
    scheduled=true;
    requestAnimationFrame(()=>{
      scheduled=false;
      if(exporting)return;
      const w=Math.min(1280,Math.max(120,Math.round(frame.clientWidth*(fast?1:1.8))));
      paint(w,Math.max(1,Math.round(w/aspect)),fast?8:32);
    });
  }
  function counts(){
    let groups=0,faces=0;
    model.traverseVisible(n=>{
      if(n.isMesh){
        groups++;
        faces+=(n.geometry.index?.count??n.geometry.attributes.position.count)/3*(n.count??1);
      }
    });
    $('#counts').textContent=groups+' 个构件　/　'+faces.toLocaleString('en-US')+' 个三角面';
  }
  function rebuild(){
    const next=spec.create({...args},payload);
    if(!next?.isObject3D)throw Error('create() 应返回 Three.js 三维对象。');
    if(model){
      world.remove(model);
      model.traverse(n=>{
        n.geometry?.dispose();
        if(n.material)for(const m of [n.material].flat())m.dispose();
      });
    }
    model=next;
    world.add(model);
    counts();
    request();
  }

  if(IS_MODEL){
    const manager=new T.LoadingManager();
    manager.setURLModifier(url=>{
      if(!/^(data|blob):/.test(url))throw Error('需要内嵌的模型资源。');
      return url;
    });
    model=(await new GLTFLoader(manager).parseAsync(raw,'')).scene;
    world.add(model);
    model.traverse(n=>{
      if(!n.isMesh)return;
      const label=spec.layer?.(n) || n.userData.name || n.name || '未命名网格';
      if(!layers.has(label)){
        const row=document.createElement('label'),box=document.createElement('input');
        box.type='checkbox';box.checked=true;
        row.append(text('span',label),box);
        $('#layers').append(row);
        const children=[];
        layers.set(label,{box,children});
        box.onchange=()=>{
          children.forEach(child=>child.visible=box.checked);
          counts();request();
        };
      }
      layers.get(label).children.push(n);
    });
    $('#visibility').hidden=layers.size<2;
    $('#glb').textContent='↓　原始 GLB';
    counts();
  }else{
    for(const [key,label,min,max,value,step=.01] of options){
      const row=document.createElement('div'),cap=text('label',label),out=text('output',value);
      const el=document.createElement('input');
      Object.assign(el,{type:'range',min,max,step,value,id:'arg-'+key});
      args[key]=+el.value;
      cap.htmlFor=el.id;cap.append(out);row.append(cap,el);$('#sliders').append(row);
      el.oninput=()=>{
        args[key]=+el.value;out.value=el.value;
        try{rebuild();hint.textContent=help;}catch(e){hint.textContent=e.message;}
      };
    }
    $('#parameters').hidden=!options.length;
    rebuild();
  }

  const bounds=new T.Box3().setFromObject(model);
  const size=bounds.getSize(new T.Vector3());
  if(bounds.isEmpty()||!Number.isFinite(size.length())||size.length()===0)throw Error('缺少有效几何。');
  const preset=spec.framing??{};
  const center=preset.center?new T.Vector3(...preset.center):bounds.getCenter(new T.Vector3());
  const span=preset.width??Math.max(size.x,size.y*aspect)*1.13;
  const distance=preset.distance??Math.max(size.length()*2,span*1.6);
  Object.assign(cam,{left:-span/2,right:span/2,top:span/aspect/2,bottom:-span/aspect/2,
    near:preset.near??distance/1000,far:preset.far??distance*3});
  function choose(index){
    view=index;
    const target=index===2&&preset.detail?new T.Vector3(...preset.detail):center;
    orbit.target.copy(target);
    const pose=(preset.directions??[[0,0,1],[-.43,.28,.86],[.14,.1,.985]])[index];
    cam.position.copy(target).add(new T.Vector3(...pose).setLength(distance));
    cam.zoom=index===2?(preset.detailZoom??2.15):index===1?.85:1;
    cam.updateProjectionMatrix();
    orbit.update();
    views.forEach((el,i)=>el.classList.toggle('active',index===i));
    request();
  }
  choose(0);
  if(spec.setup)draw=spec.setup(renderer,world,cam,model);
  else{
    world.add(new T.HemisphereLight(0xfff9f0,0xf0ccaf,1.42));
    for(const [x,y,z,c,i] of [[-4,5,3,0xfff8ef,2.65],[3,2,-3,0xffdeac,3.5],[4,-1,3,0xa1caef,.68]]){
      const l=new T.DirectionalLight(c,i);
      l.position.set(x,y,z);world.add(l);
    }
  }
  views.forEach((el,i)=>el.onclick=()=>choose(i));
  $('#reset').onclick=()=>{
    for(const {box,children} of layers.values()){
      box.checked=true;children.forEach(n=>n.visible=true);
    }
    for(const [key,,,,value] of options){
      const el=document.getElementById('arg-'+key);
      el.value=value;args[key]=+el.value;
      el.parentElement.querySelector('output').value=el.value;
    }
    if(options.length)rebuild();
    counts();choose(0);
  };
  orbit.addEventListener('start',()=>{
    fast=true;view=-1;views.forEach(el=>el.classList.remove('active'));
  });
  orbit.addEventListener('change',request);
  orbit.addEventListener('end',()=>{fast=false;request();});
  new ResizeObserver(request).observe(frame);
  $('#png').onclick=async()=>{
    exporting=true;$('#png').disabled=true;hint.textContent='正在渲染当前视角…';
    try{
      const canvas=document.createElement('canvas');
      canvas.width=PNG_WIDTH;canvas.height=PNG_HEIGHT;
      const factor=Math.min(1.25,renderer.capabilities.maxTextureSize/Math.max(PNG_WIDTH,PNG_HEIGHT));
      if(factor<1)throw Error('导出尺寸超出显卡限制。');
      const w=Math.round(PNG_WIDTH*factor),h=Math.round(PNG_HEIGHT*factor);
      paint(w,h,48);
      const gl=renderer.getContext();
      if(gl.isContextLost()||gl.drawingBufferWidth!==w||gl.drawingBufferHeight!==h)
        throw Error('完整画幅渲染失败，请调小尺寸。');
      const ctx=canvas.getContext('2d');
      ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
      ctx.drawImage(renderer.domElement,0,0,canvas.width,canvas.height);
      save(await new Promise(f=>canvas.toBlob(f)),'cover.png');
      hint.textContent=help;
    }catch(e){hint.textContent=e.message;}
    finally{exporting=false;$('#png').disabled=false;request();}
  };
  $('#glb').onclick=async()=>{
    $('#glb').disabled=true;
    try{
      const bytes=IS_MODEL?raw:await new GLTFExporter().parseAsync(model,{binary:true});
      save(new Blob([bytes],{type:'model/gltf-binary'}),'cover.glb');
    }catch(e){hint.textContent=e.message;}
    finally{$('#glb').disabled=false;}
  };
  ready=true;
  paint(580,Math.round(580/aspect),32);
  if(renderer.getContext().isContextLost())throw Error('WebGL 显存不足');
  $('#load').hidden=true;
  $('#glb').disabled=false;$('#png').disabled=false;
  request();
}
init().catch(e=>{$('#load').textContent='无法加载场景。'+e.message;console.error(e);});
