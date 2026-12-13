// Input is an equally spaced, headerless rectangular grid. No georeferencing is inferred.
import * as T from 'three';
export const caption='等间距二维网格。首行在远端，颜色表示相对数值。垂向起伏为显示参数。';
export const controls=[['height','起伏幅度',0,1.3,.52]];
export const framing={directions:[[0,.82,1],[-.78,.5,1],[.17,.56,1]]};

export function parse(bytes){
  if(!bytes)throw Error('请提供无表头的数值网格 CSV。');
  const rows=new TextDecoder().decode(bytes).trim().split(/\r?\n/);
  const width=rows[0].split(',').length, height=rows.length;
  if(width<2||height<2)throw Error('至少需要两行和两列。');
  const z=new Float64Array(height*width);
  let min=Infinity,max=-Infinity;
  rows.forEach((row,i)=>{
    const cells=row.split(',');
    if(cells.length!==width)throw Error('网格行宽不一致。');
    for(let j=0;j<width;j++){
      const cell=cells[j].trim(),value=Number(cell);
      if(!cell||!Number.isFinite(value))throw Error('无效网格值，检查第 '+(i+1)+' 行。');
      z[i*width+j]=value;
      min=Math.min(value,min);max=Math.max(value,max);
    }
  });
  return {width,height,z,min,max};
}

export function create({height:amplitude},{width,height,z,min,max}){
  const step=4/Math.max(width-1,height-1);
  const g=new T.PlaneGeometry((width-1)*step,(height-1)*step,width-1,height-1);
  g.rotateX(-Math.PI/2);
  const pos=g.getAttribute('position'), rgb=new Float32Array(3*z.length);
  const stops=[0x183d68,0x158f9c,0x9bd4ab,0xffda83,0xea5b3a].map(c=>new T.Color(c));
  const color=new T.Color();
  for(let i=0;i<z.length;i++){
    const t=max===min?.5:(z[i]-min)/(max-min);
    pos.setY(i,(t-.5)*amplitude);
    const j=Math.min(3,Math.floor(4*t));
    color.lerpColors(stops[j],stops[j+1],4*t-j).toArray(rgb,3*i);
  }
  g.setAttribute('color',new T.BufferAttribute(rgb,3));
  g.computeVertexNormals();
  const mesh=new T.Mesh(g,new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.78}));
  mesh.name='Relative scalar field';
  return mesh;
}
