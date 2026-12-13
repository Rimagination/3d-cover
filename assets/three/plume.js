import * as T from 'three';

export const caption = '参数化地幔柱示意，滑块控制外形。各项数值没有观测含义。';
export const controls = [
  ['head', '柱头宽度', .55, 1.22, 1],
  ['stem', '柱身粗细', .55, 1.92, 1],
  ['curve', '弯曲幅度', 0, 1.15, .68],
];
export const framing = { center:[0,-.08,0], width:4.4, detail:[-.14,1.22,0], detailZoom:1.52 };


const ramp=[0xefe2a6,0xf5ba59,0xe7712d,0xe33c24,0xc31724].map(c=>new T.Color(c));
const clamp=x=>Math.min(1,Math.max(0,x));
export function create(params){
  const group=new T.Group();
  group.name="Plume study";
  const surface=new T.MeshStandardMaterial({vertexColors:true,roughness:.39,metalness:.035,side:T.DoubleSide});
  function conduit(name,profile,phase){
    // One vertex at each pole; adjacent radial strips share their closing edge.
    const steps=144,segments=128;
    const profilePoints=new T.SplineCurve(profile.map(p=>new T.Vector2(...p))).getPoints(steps);
    const positions=[0,profilePoints[0].y,0],indices=[];
    const top=1+segments*(steps-1);
    for(let i=0;i<segments;i++){
      const a=2*Math.PI*i/segments;
      for(let j=1;j<steps;j++){
        const p=profilePoints[j];
        positions.push(p.x*Math.sin(a),p.y,p.x*Math.cos(a));
      }
    }
    positions.push(0,profilePoints[steps].y,0);
    for(let i=0;i<segments;i++){
      const v=1+i*(steps-1), w=1+((i+1)%segments)*(steps-1);
      indices.push(0,w,v);
      for(let j=0;j<steps-2;j++)indices.push(v+j,w+j,v+j+1, w+j+1,v+j+1,w+j);
      indices.push(v+steps-2,w+steps-2,top);
    }
    const g=new T.BufferGeometry();
    g.setAttribute('position',new T.Float32BufferAttribute(positions,3));
    g.setIndex(indices);
    const attr=g.attributes.position;
    const colors=[];
    for(let i=0;i<attr.count;i++){
      const x=attr.getX(i),y=attr.getY(i),z=attr.getZ(i),a=Math.atan2(x,z);
      const t=clamp((y+2.36)/4.35);
      const wave=1+.058*Math.sin(3*a+4*t+phase)+.022*Math.cos(7*a-8*t)+.013*Math.sin(5*a+9*t);
      const bend=params.curve*Math.sin(t*5.7+phase)*.43;
      const r=wave*(1.+(params.head-1)*clamp((y-.9)/.72)+(params.stem-1)*Math.exp(-Math.pow((y-.2)/.82,2)));
      attr.setXYZ(i,x*r+bend,y+.05*x*Math.sin(a*4+1)+.12*x,z*r*.84+.15*Math.cos(t*5+phase));
      const f=Math.min(3.999,4*t),j=Math.floor(f);
      colors.push(...ramp[j].clone().lerp(ramp[j+1],f-j).toArray());
    }
    g.setAttribute('color',new T.Float32BufferAttribute(colors,3));
    g.computeVertexNormals();
    const m=new T.Mesh(g,surface);
    m.name=name;
    group.add(m);
  }
  conduit('Uplift',[[0,-2.25],[1.38,-2.26],[1.76,-2.09],[1.64,-1.82],[.95,-1.57],[.62,-1.25],[.38,-.78],[.25,-.17],[.19,.45],[.26,.99],[.5,1.28],[1.08,1.48],[1.31,1.64],[1.2,1.85],[.75,1.97],[0,2.01]],.2);
  return group;
}
