import * as T from 'three';

// The mantle GLB stores display-referred RGB values and a rotation to its cover view.
// Shade in that same display space so the numerical colormap is not gamma-encoded twice.
export function paint(terrain=false){
 return new T.ShaderMaterial({
   side:T.DoubleSide,vertexColors:true,
   uniforms:{terrain:{value:terrain}},
   vertexShader:`
   varying vec3 base, worldN;
   void main(){
    base=color.rgb;
    worldN=mat3(modelMatrix)*normal;
    gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
   }`,
   fragmentShader:`
   varying vec3 base, worldN;
   uniform bool terrain;
   void main(){
    vec3 n=normalize(worldN);
    if(!gl_FrontFacing)n=-n;
    vec3 view=vec3(viewMatrix[0][2],viewMatrix[1][2],viewMatrix[2][2]);
    if(dot(n,view)<0.)n=-n;
    float lum=dot(n,vec3(-.59,.348,.726));
    float incidence=max(dot(n,view),0.);
    float spec=pow(max(dot(n,normalize(view+vec3(-.6,.476,.645))),0.),32.);
    float L=terrain?.87+.21*max(lum,0.)+.10*lum: .967+.103*lum+.03*max(0.,lum);
    vec3 c=base*L*1.012+spec*(terrain?.055:.029)+(terrain?.013:.018)*pow(max(0.,1.-incidence),3.);
    if(terrain)c=c*vec3(1.01,.972,.994)+vec3(.008,0.,.014);
    else{
      c=c*(.945+.045*lum)+.016;
      if(base.b>base.r*.84)c=c*vec3(.96,.961,.97)+vec3(.027,.036,.049);
    }
    gl_FragColor=vec4(c,terrain?.45:1.);
   }`
 });
}

export function composite(renderer,world,cam){
 const rt=new T.WebGLRenderTarget(2,2,{minFilter:T.NearestFilter,magFilter:T.NearestFilter});
 rt.depthTexture=new T.DepthTexture(2,2,T.UnsignedIntType);
 const pass=new T.Scene(), ortho=new T.OrthographicCamera(-1,1,1,-1,0,2);
 const uniforms={image:{value:rt.texture},depthBuf:{value:rt.depthTexture},zoom:{value:1},levels:{value:32},cover:{value:false}};
 const mat=new T.ShaderMaterial({
   uniforms,depthTest:false,depthWrite:false,
   vertexShader:`varying vec2 coord;void main(){coord=uv;gl_Position=vec4(position.xy,0.,1.);}`,
   fragmentShader:`
   varying vec2 coord;
   uniform sampler2D image,depthBuf;
   uniform int levels;
   uniform float zoom;
   uniform bool cover;
   const vec2 screen=vec2(440.,584.);
   float sat(float x){return clamp(x,0.,1.);}
   void main(){
    vec4 col=texture2D(image,coord);
    float depth=texture2D(depthBuf,coord).x;
    bool sky=depth>.9999;
    bool land=col.a<.72;
    float y=(1.-coord.y)*584.;
    float polar=cover?sat((y-132.)/30.):1.;
    float bright=0.,occ=0.;
    float seed=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
    vec2 d=vec2(cos(seed*6.2831853),sin(seed*6.2831853));
    float z=(10.-(.1+depth*29.9))*100.;
    if(sky)z=(-99.-.64270449*(355.5-y))/.76611418+62.;
    float reach=sky?84.:(land?1.8:33.);
    for(int i=0;i<48;i++){
     if(i>=levels)break;
     d=mat2(-.73737,.67549,-.67549,-.73737)*d;
     float f=(float(i)+.6)/float(levels);
     float radius=reach*f*f+.24;
     vec2 p=coord+d*radius*zoom/screen;
     float nz=(10.-(.1+texture2D(depthBuf,p).x*29.9))*100.;
     float delta=nz-z;
     float shade=smoothstep(.14,1.25,delta/(radius+.07))*(1.-smoothstep(.9,1.8,delta/reach));
     occ+=shade;
     bright+=shade*max(0.,dot(d,vec2(-.76,.65)));
    }
    occ/=float(levels);bright/=float(levels);
    vec3 rgb=col.rgb;
    if(sky){
      rgb=vec3(.462,.773,.921)+sat((y-155.)/330.)*vec3(.253,.107,-.085);
      rgb-=(vec3(.32,.17,.056)*occ+vec3(.28,.22,.105)*bright)*sat((y-140.)/60.)*sat((494.-y)/140.);
      rgb+=vec3(.05,.04,.027)*sat((y-138.)/116.);
      if(cover&&y>513.&&coord.x<.693)rgb=vec3(.90,.844,.57);
      if(cover&&y>513.&&coord.x>.805)rgb=vec3(.875,.866,.85);
    }else{
      rgb*=1.-(land?.16:.245)*occ-(land?.045:.145)*bright;
      if(land)rgb+=vec3(.003,.008,.009);
      if(!land)rgb=mix(vec3(.469,.772,.923),rgb,.095+.905*polar*polar);
    }
    gl_FragColor=vec4(rgb,1.);
   }`
 });
 pass.add(new T.Mesh(new T.PlaneGeometry(2,2),mat));
 return function draw(w,h,cover,levels){
   rt.setSize(w,h);
   uniforms.zoom.value=cam.zoom;
   uniforms.levels.value=levels;
   uniforms.cover.value=cover;
   renderer.setRenderTarget(rt);
   renderer.render(world,cam);
   renderer.setRenderTarget(null);
   renderer.render(pass,ortho);
 };
}

// Only for the Pacific model reconstructed in GoodMotion. The lighting pass uses
// the original 440 by 584 coordinate system with its original project transform.
export const caption='地表来自 ETOPO1，浅部轮廓参考公开网格，深部按论文图 3a 补建。当前页面加载原有 GLB，使用实时近似阴影。';
export const framing={center:[0,.005,0],width:4.4,distance:10,near:.1,far:30,
  detail:[-.37,-.93,0],detailZoom:2.13};
export function layer(n){
  return ['','陆地与海岸','陆地与海岸','浅部异常轮廓','地幔柱与深部热区',
    '俯冲板片','俯冲板片','装饰高光'][Number(n.name.slice(0,2))];
}
export function setup(renderer,world,camera,model){
  if(Math.abs(camera.right/camera.top-440/584)>.001)
    throw Error('地幔柱专用视图需要 440 × 584 等比例画幅。');
  const materials=[paint(false),paint(true)];
  model.traverse(n=>{
    if(!n.isMesh)return;
    if(!layer(n)||!n.geometry.attributes.color)throw Error('请使用与地幔柱样片匹配的模型。');
    n.material.dispose();
    n.material=materials[Number(n.name.slice(0,2))<=2?1:0];
  });
  return composite(renderer,world,camera);
}
