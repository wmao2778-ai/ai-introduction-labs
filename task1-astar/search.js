/* A* 核心：纯 JavaScript；界面和自动化测试共用此文件。 */
(function(root){
'use strict';
class MinHeap {
  constructor(compare){this.items=[];this.compare=compare;}
  get length(){return this.items.length;}
  push(value){const a=this.items; a.push(value);let i=a.length-1;while(i>0){const p=(i-1)>>1;if(this.compare(a[p],value)<=0)break;a[i]=a[p];i=p;}a[i]=value;}
  pop(){const a=this.items;if(!a.length)return undefined;const first=a[0],last=a.pop();if(a.length){let i=0;while(i*2+1<a.length){let c=i*2+1;if(c+1<a.length&&this.compare(a[c+1],a[c])<0)c++;if(this.compare(last,a[c])<=0)break;a[i]=a[c];i=c;}a[i]=last;}return first;}
}
function validate(map){
  const {width,height,cells,start,goal}=map;
  if(!Number.isInteger(width)||!Number.isInteger(height)||width<1||height<1||cells.length!==width*height)throw Error('地图尺寸或格子数量不合法');
  if(cells.some(c=>!Number.isFinite(c)||c<0))throw Error('地形代价必须为非负有限数（0 表示障碍）');
  for(const id of [start,goal])if(!Number.isInteger(id)||id<0||id>=cells.length||cells[id]===0)throw Error('起点与终点必须在可通行格内');
}
function neighbors(map,id,diagonal=false){
  const {width:w,height:h,cells}=map,x=id%w,y=Math.floor(id/w),out=[];
  const dirs=diagonal?[[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]]:[[1,0],[-1,0],[0,1],[0,-1]];
  for(const [dx,dy] of dirs){const nx=x+dx,ny=y+dy;if(nx<0||ny<0||nx>=w||ny>=h)continue;const next=ny*w+nx;if(!cells[next])continue;
    // 对角移动时不穿过两个正交方向的障碍拐角。
    if(dx&&dy&&(!cells[y*w+nx]||!cells[ny*w+x]))continue;
    out.push({id:next,cost:cells[next]*(dx&&dy?Math.SQRT2:1)});
  }return out;
}
function search(map,options={}){
  validate(map);const {diagonal=false,heuristic='distance',record=false}=options;
  if(!['distance','zero'].includes(heuristic))throw Error('未知启发函数');
  const t=typeof performance!=='undefined'?performance.now():Date.now();
  const n=map.cells.length,g=new Float64Array(n).fill(Infinity),parent=new Int32Array(n).fill(-1),closed=new Set(),frontier=new Map(),steps=[];
  const minCost=Math.min(...map.cells.filter(c=>c>0)),gx=map.goal%map.width,gy=Math.floor(map.goal/map.width);
  const h=id=>{if(heuristic==='zero')return 0;const dx=Math.abs(id%map.width-gx),dy=Math.abs(Math.floor(id/map.width)-gy);return minCost*(diagonal?Math.max(dx,dy)+(Math.SQRT2-1)*Math.min(dx,dy):dx+dy);};
  let serial=0,expanded=0,peak=1,generated=1,found=false;
  const compare=(a,b)=>a.f-b.f||a.h-b.h||a.order-b.order,heap=new MinHeap(compare);
  const entry=(id,cost)=>({id,g:cost,h:h(id),f:cost+h(id),order:serial++});
  g[map.start]=0;const first=entry(map.start,0);heap.push(first);frontier.set(first.id,first);
  while(heap.length){const cur=heap.pop();if(cur.g!==g[cur.id]||closed.has(cur.id))continue;frontier.delete(cur.id);closed.add(cur.id);expanded++;
    const opened=[];
    if(cur.id===map.goal)found=true;
    else for(const next of neighbors(map,cur.id,diagonal)){
      const candidate=cur.g+next.cost;
      if(candidate+1e-10<g[next.id]){g[next.id]=candidate;parent[next.id]=cur.id;closed.delete(next.id);const e=entry(next.id,candidate);heap.push(e);frontier.set(e.id,e);opened.push(e.id);generated++;}
    }
    peak=Math.max(peak,frontier.size);
    if(record)steps.push({current:cur.id,g:cur.g,h:cur.h,f:cur.f,opened,frontierIds:[...frontier.keys()],top:[...frontier.values()].sort(compare).slice(0,7),openCount:frontier.size,closedCount:closed.size});
    if(found)break;
  }
  const path=[];if(found){for(let id=map.goal;id!==-1;id=parent[id])path.push(id);path.reverse();}
  const end=typeof performance!=='undefined'?performance.now():Date.now();
  return {found,path,cost:found?g[map.goal]:null,expanded,generated,peak,elapsedMs:end-t,steps,diagonal,heuristic};
}
function seededRandom(seed){return ()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296;};}
function makeMap(kind='maze',seed=2026){
  const width=28,height=18,cells=Array(width*height).fill(1),start=2*width+2,goal=15*width+25,random=seededRandom(seed);
  if(kind==='maze')for(const x of [7,14,21])for(let y=0;y<height;y++)if(Math.abs(y-({7:13,14:4,21:12}[x]))>1)cells[y*width+x]=0;
  if(kind==='weighted')for(let y=2;y<16;y++)for(let x=8;x<21;x++)cells[y*width+x]=5;
  if(kind==='random')for(let i=0;i<cells.length;i++)if(random()<.25)cells[i]=0;
  if(kind==='blocked')for(let y=0;y<height;y++)cells[y*width+14]=0;
  cells[start]=cells[goal]=1;return {width,height,cells,start,goal};
}
const api={MinHeap,neighbors,search,seededRandom,makeMap,validate};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.AStar=api;
})(typeof window!=='undefined'?window:globalThis);
