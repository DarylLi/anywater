export const g=9.81, dt=1/120, clamp=x=>Math.min(1,Math.max(0,x))
const {sin,cos,abs}=Math
// World-space bins for folded Lagrangian geometry. Interpolate nearby samples,
// favoring the upper branch in a breaking crest.
export class Ocean {
 constructor(bytes){
  this.b=bytes
  this.head=new Int32Array(160*160)
  this.next=new Int32Array(448**2)
  this.xyz=new Float32Array(448**2*3)
 }
 update(f){
  const {xyz,b,head,next}=this
  this.frame=f
  head.fill(-1)
  for(let j=0,i=0;j<448;j++)for(let k=0;k<448;k++,i++){
   const p=4*(f*448**2+i)
   const x=xyz[3*i]=(k-224)*.068+(b[p+2]-127.5)*9/255
   xyz[3*i+1]=(b[p]-127.5)*7/255
   const z=xyz[3*i+2]=(j-224)*.068+(b[p+1]-127.5)*9/255
   const cell=Math.floor(x*5+80)+160*Math.floor(z*5+80)
   next[i]=head[cell];head[cell]=i
  }
 }
 sample(x,z){
  const {xyz,b,head,next,frame}=this
  const cell=Math.floor(x*5+80)+160*Math.floor(z*5+80)
  let h=0,w=0,u=0
  for(let a=-160;a<=160;a+=160)for(let c=-1;c<=1;c++)
   for(let i=head[cell+a+c];i>=0;i=next[i]){
    const d=(xyz[i*3]-x)**2+(xyz[i*3+2]-z)**2
    if(d>.04)continue
    const y=xyz[i*3+1],weight=(1-d*25)**2*Math.exp(2*y)/(.004+d)
    const p=4*(frame*448**2+i)+1
    h+=weight*y;w+=weight
    u+=weight*(b[p-12*448**2]-b[p+12*448**2])*36/255
   }
  if(!w)throw Error('No sea support at '+[x,z])
  return {h:h/w,u:u/w}
 }
}
export function beam(x){return .91*(1-.18*(x/2.6)**2-.77*Math.max(0,x/2.6)**3)}
export class Hull {
 constructor(x,z,yaw){
  this.x=x;this.z=z;this.yaw=yaw
  this.q=[0,0,0];this.v=[0,0,0]
  this.cells=[]
  for(let i=-12;i<=12;i++)for(let j=-3;j<=3;j++){
   const a=i*.208,b=beam(a)*j/3.5
   this.cells.push({a,b,area:.208*2*beam(a)/7,d:.46-.17*(j/3.5)**2-.1*(a/2.6)**2})
  }
  this.mass=this.cells.reduce((s,p)=>s+p.d*p.area*1025,0)
  const cx=this.cells.reduce((s,p)=>s+p.d*p.area*1025*p.a,0)/this.mass
  for(const p of this.cells)p.arm=[1,p.a-cx,-p.b]
  this.cx=cx
 }
 advance(sample){
  const {cells,q,v,mass,yaw}=this
  for(const p of cells){
   p.prev=p.h
   p.h=sample(this.x+p.a*cos(yaw)+p.b*sin(yaw),this.z-p.a*sin(yaw)+p.b*cos(yaw)).h
   p.prev??=p.h
  }
  // Fixed station and heading. Small-angle heave, pitch and roll with added mass.
  for(let s=1;s<=5;s++){
   const force=[-mass*g,0,0]
   for(const {arm:[,a,b],area,d,h,prev} of cells){
    const depth=d+prev+(h-prev)*s/5-q[0]-a*q[1]-b*q[2]
    const relative=v[0]+a*v[1]+b*v[2]-(h-prev)*24
    const lift=1025*area*Math.max(0,g*Math.min(depth,d+.78)-1.45*relative*clamp(depth/.24))
    force[0]+=lift;force[1]+=a*lift;force[2]+=b*lift
   }
   for(let k=0;k<3;k++){
    v[k]+=dt*(force[k]/(mass*[1.4,3.15,.52][k])-1.5*v[k])
    q[k]+=dt*v[k]
   }
  }
 }
}
export const wall=-1.5,corner=3.8
export class Break {
 constructor(){
  this.rows=[];this.drops=[];this.foam=[]
  let seed=1234
  this.rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296)
 }
 advance(sample){
  const random=this.rand,row=[]
  for(let j=0;j<138;j++){
   const x=corner+j*.055,{h,u}=sample(x,wall+.14)
   const power=clamp((u-.72)/2.35)*clamp((h-.04)/1.38)
   const ripple=sin(x*4.1)+.6*cos(x*11)+.3*cos(x*29)
   const speed=power*(7.8+1.35*ripple)
   const p={x,y:h-.11,z:wall+.03,vx:.41*sin(x*5)*power,vy:speed,vz:power*(2.05+.6*ripple),power,age:0}
   row.push(p)
   for(let i=0;i<Math.floor(power**1.65*48+random());i++){
    const fine=random()
    this.drops.push({...p,x:x+.055*random(),vx:p.vx+(random()-.54)*4*power,
     vy:speed*(.19+.99*random()),vz:p.vz*(.25+random()*2),r:fine<.06?.25+.2*random():.005+.052*fine**4,drag:.13+.68*(1-fine)})
   }
  }
  this.rows.unshift(row);this.rows.length=Math.min(this.rows.length,33)
  function move(p){
   const drag=1-(p.drag??.16)/24
   p.age+=1/24;p.vy=p.vy*drag-g/24;p.vx*=drag;p.vz*=drag
   p.x+=p.vx/24;p.y+=p.vy/24;p.z+=p.vz/24
  }
  for(const r of this.rows.slice(1))for(const p of r)move(p)
  this.drops=this.drops.filter(p=>{
   move(p)
   if(p.vy>0)return true
   if(p.y>sample(p.x,p.z).h)return true
   if(random()<.045)this.foam.push({x:p.x,z:p.z,age:0})
   return false
  })
  this.foam=this.foam.filter(p=>{
   p.age+=1/24;p.z+=.019;p.x-=.006
   p.y=sample(p.x,p.z).h+.039
   return p.age<1.75
  })
 }
}
