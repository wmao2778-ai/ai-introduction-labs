// 独立线性扫描 Dijkstra 作为最短路 oracle，不复用被测最小堆或邻接函数。
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const A=require('../task1-astar/search.js');let checks=0;
function oracle(m,diagonal){const dist=Array(m.cells.length).fill(Infinity),done=new Set();dist[m.start]=0;
  while(true){let best=-1;for(let i=0;i<dist.length;i++)if(!done.has(i)&&(best===-1||dist[i]<dist[best]))best=i;if(best===-1||!Number.isFinite(dist[best]))return null;if(best===m.goal)return dist[best];done.add(best);const x=best%m.width,y=Math.floor(best/m.width);
    for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){if((!dx&&!dy)||(!diagonal&&dx&&dy))continue;const nx=x+dx,ny=y+dy;if(nx<0||ny<0||nx>=m.width||ny>=m.height)continue;const next=ny*m.width+nx;if(!m.cells[next]||(dx&&dy&&(!m.cells[y*m.width+nx]||!m.cells[ny*m.width+x])))continue;dist[next]=Math.min(dist[next],dist[best]+m.cells[next]*Math.hypot(dx,dy));}
  }
}
function verify(m,diagonal=false){const r=A.search(m,{diagonal,record:true}),expected=oracle(m,diagonal);assert.equal(r.found,expected!==null);if(r.found){assert.ok(Math.abs(r.cost-expected)<1e-8);assert.equal(r.path[0],m.start);assert.equal(r.path.at(-1),m.goal);let cost=0;for(let i=1;i<r.path.length;i++){const p=r.path[i-1],q=r.path[i],dx=Math.abs(p%m.width-q%m.width),dy=Math.abs(Math.floor(p/m.width)-Math.floor(q/m.width));assert.ok(m.cells[q]>0&&dx<=1&&dy<=1&&dx+dy>0);if(!diagonal)assert.equal(dx+dy,1);if(dx&&dy){assert.ok(m.cells[Math.floor(p/m.width)*m.width+q%m.width]>0);assert.ok(m.cells[Math.floor(q/m.width)*m.width+p%m.width]>0);}cost+=m.cells[q]*Math.hypot(dx,dy);}assert.ok(Math.abs(cost-r.cost)<1e-8);}checks++;return r;}
const summary=[];
for(const kind of ['empty','maze','weighted','random','blocked'])for(const diagonal of [false,true]){const m=A.makeMap(kind),a=verify(m,diagonal),u=A.search(m,{diagonal,heuristic:'zero'});assert.equal(a.found,u.found);if(a.found)assert.ok(Math.abs(a.cost-u.cost)<1e-8);summary.push({scenario:kind,diagonal,found:a.found,cost:a.cost,steps:a.path.length? a.path.length-1:null,aExpanded:a.expanded,uExpanded:u.expanded,aPeak:a.peak,uPeak:u.peak,aMs:a.elapsedMs,uMs:u.elapsedMs});}
for(let seed=1;seed<=100;seed++){const rnd=A.seededRandom(seed),m={width:9,height:7,cells:Array.from({length:63},()=>rnd()<.24?0:rnd()<.35?5:1),start:0,goal:62};m.cells[0]=m.cells[62]=1;verify(m,false);verify(m,true);}
verify({width:1,height:1,cells:[1],start:0,goal:0});
const corner={width:2,height:2,cells:[1,0,0,1],start:0,goal:3};assert.equal(verify(corner,true).found,false);
const weighted={width:3,height:2,cells:[1,20,1,1,1,1],start:0,goal:2};assert.equal(verify(weighted).cost,4);
assert.throws(()=>A.search({width:2,height:1,cells:[1,-1],start:0,goal:1}));checks++;
const r=A.search(A.makeMap(),{record:true});assert.equal(r.steps.length,r.expanded);assert.equal(r.steps.at(-1).current,A.makeMap().goal);checks++;
const heap=new A.MinHeap((a,b)=>a-b);[5,1,9,3,3,-1].forEach(x=>heap.push(x));assert.deepEqual(Array.from({length:6},()=>heap.pop()),[-1,1,3,3,5,9]);checks++;
fs.mkdirSync(path.join(__dirname,'../task1-astar/results'),{recursive:true});fs.writeFileSync(path.join(__dirname,'../task1-astar/results/benchmarks.json'),JSON.stringify({checks,randomMaps:100,summary},null,2));console.log(`A*: ${checks} checks passed; 100 random maps x 2 movement modes match independent Dijkstra.`);
