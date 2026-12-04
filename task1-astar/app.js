'use strict';
const $=id=>document.getElementById(id),canvas=$('map'),ctx=canvas.getContext('2d');
let map=AStar.makeMap(),tool='wall',result=null,cursor=0,timer=null,drag=false,seed=2026,focusId=null;
const fmt=n=>n==null?'—':Number.isInteger(n)?String(n):n.toFixed(2),pos=id=>`(${id%map.width},${Math.floor(id/map.width)})`;
function stop(){if(timer)clearInterval(timer);timer=null;$('run').textContent=result&&cursor===result.steps.length?'重新播放':'继续搜索';}
function invalidate(){stop();result=null;cursor=0;$('run').textContent='开始搜索';$('comparison').innerHTML='<p class="empty">地图或规则已改变，点击运行对照重新计算。</p>';render();}
function compute(){if(!result)result=AStar.search(map,{diagonal:$('moves').value==='8',record:true});}
function state(){const closed=new Set();for(let i=0;i<cursor;i++)closed.add(result.steps[i].current);return {closed,frame:cursor?result.steps[cursor-1]:null};}
function draw(closed,frame){const cw=canvas.width/map.width,ch=canvas.height/map.height,frontier=new Set(frame?.frontierIds||[]),path=new Set(cursor===result?.steps.length?result.path:[]);
  ctx.clearRect(0,0,canvas.width,canvas.height);
  for(let i=0;i<map.cells.length;i++){const x=i%map.width*cw,y=Math.floor(i/map.width)*ch;let color=map.cells[i]===0?'#263b55':map.cells[i]===5?'#efd9a4':'#f3f6fb';if(closed.has(i))color='#e0e8f6';if(frontier.has(i))color='#a5bcfa';if(path.has(i))color='#315be8';if(i===map.start)color='#007d78';if(i===map.goal)color='#ec8063';ctx.fillStyle=color;ctx.fillRect(x+1,y+1,cw-2,ch-2);
    if(i===map.start||i===map.goal){ctx.fillStyle='#fff';ctx.font='bold 16px system-ui';ctx.textAlign='center';ctx.fillText(i===map.start?'S':'G',x+cw/2,y+ch/2+6);}
    else if(map.cells[i]===5&&!closed.has(i)&&!path.has(i)){ctx.fillStyle='#9c7c3c';ctx.font='11px system-ui';ctx.textAlign='center';ctx.fillText('5',x+cw/2,y+ch/2+4);}
  }
  if(frame){ctx.strokeStyle='#315be8';ctx.lineWidth=3;ctx.strokeRect(frame.current%map.width*cw+3,Math.floor(frame.current/map.width)*ch+3,cw-6,ch-6);}
  if(focusId!==null){ctx.strokeStyle='#f08922';ctx.lineWidth=3;ctx.strokeRect(focusId%map.width*cw+3,Math.floor(focusId/map.width)*ch+3,cw-6,ch-6);}
}
function render(){const {closed,frame}=result?state():{closed:new Set(),frame:null},done=result&&cursor===result.steps.length;
  draw(closed,frame);$('cost').textContent=done?fmt(result.cost):'—';$('length').textContent=done&&result.found?result.path.length-1:'—';$('expanded').textContent=cursor;$('open-count').textContent=(frame?.openCount||0)+' 个节点';$('closed-count').textContent=closed.size+' 个节点';$('step-count').textContent=`${cursor} / ${result?.steps.length||0}`;
  $('current').innerHTML=frame?`节点：${pos(frame.current)}<br>g：${fmt(frame.g)}<br>h：${fmt(frame.h)}<br>f：${fmt(frame.f)}`:'节点：—<br>g：—<br>h：—<br>f：—';
  $('open-table').innerHTML=frame?.top.length?'<table><thead><tr><th>节点</th><th>g</th><th>h</th><th>f</th></tr></thead><tbody>'+frame.top.map(e=>`<tr><td>${pos(e.id)}</td><td>${fmt(e.g)}</td><td>${fmt(e.h)}</td><td>${fmt(e.f)}</td></tr>`).join('')+'</tbody></table>':'<p class="empty">'+(done?'Open 表为空或已到达目标。':'等待搜索，显示排序最前的 7 项。')+'</p>';
  $('closed').textContent=closed.size?[...closed].slice(-32).map(pos).join(' · '):'已扩展节点将在此列出。';
  if(done){$('status').innerHTML=result.found?`<b>找到最优路径</b>　总代价 ${fmt(result.cost)}，${result.path.length-1} 步，扩展 ${result.expanded} 个节点，Open 峰值 ${result.peak}。`:'<b>无可达路径</b>　Open 表耗尽，目标被障碍隔离。可以擦除部分障碍后重试。';$('run').textContent='重新播放';}
  else if(frame)$('status').innerHTML=`正在扩展 <b>${pos(frame.current)}</b>：f = ${fmt(frame.g)} + ${fmt(frame.h)} = ${fmt(frame.f)}，待扩展 ${frame.openCount} 个节点。`;
  else $('status').textContent='选择场景或绘制地图，然后开始搜索。蓝色路径表示最终最优解。';
  $('back').disabled=cursor===0;
}
function step(){compute();if(cursor<result.steps.length)cursor++;render();if(cursor===result.steps.length)stop();}
$('run').onclick=()=>{if(timer){stop();return;}compute();if(cursor===result.steps.length)cursor=0;$('run').textContent='暂停';timer=setInterval(()=>{for(let i=0;i<Math.ceil(+$('speed').value/3)&&cursor<result.steps.length;i++)cursor++;render();if(cursor===result.steps.length)stop();},120);};
$('step').onclick=()=>{stop();step();};$('back').onclick=()=>{stop();cursor=Math.max(0,cursor-1);render();};$('finish').onclick=()=>{stop();compute();cursor=result.steps.length;render();};$('reset').onclick=invalidate;
function newMap(){map=AStar.makeMap($('scene').value,seed++);focusId=null;invalidate();}
$('scene').onchange=newMap;$('new-map').onclick=newMap;$('moves').onchange=invalidate;
document.querySelectorAll('[data-tool]').forEach(b=>b.onclick=()=>{tool=b.dataset.tool;document.querySelectorAll('[data-tool]').forEach(x=>x.classList.toggle('active',x===b));});
function apply(id){if(id<0||id>=map.cells.length)return;if(tool==='start'||tool==='goal'){if(map.cells[id]!==0&&id!==map[tool==='start'?'goal':'start'])map[tool]=id;}
  else if(id!==map.start&&id!==map.goal)map.cells[id]=tool==='wall'?0:tool==='mud'?5:1;invalidate();}
function idAt(e){const r=canvas.getBoundingClientRect(),x=Math.floor((e.clientX-r.left)/r.width*map.width),y=Math.floor((e.clientY-r.top)/r.height*map.height);return x<0||y<0||x>=map.width||y>=map.height?-1:y*map.width+x;}
canvas.onpointerdown=e=>{drag=true;canvas.setPointerCapture(e.pointerId);apply(idAt(e));};canvas.onpointermove=e=>{if(drag&&!['start','goal'].includes(tool))apply(idAt(e));};canvas.onpointerup=()=>drag=false;canvas.onpointercancel=()=>drag=false;
canvas.onkeydown=e=>{if(focusId===null)focusId=map.start;const x=focusId%map.width,y=Math.floor(focusId/map.width);const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];if(d){e.preventDefault();focusId=Math.max(0,Math.min(map.height-1,y+d[1]))*map.width+Math.max(0,Math.min(map.width-1,x+d[0]));render();}else if(e.key===' '){e.preventDefault();apply(focusId);}};
$('compare').onclick=()=>{const opts={diagonal:$('moves').value==='8'},a=AStar.search(map,opts),u=AStar.search(map,{...opts,heuristic:'zero'});$('comparison').innerHTML='<table class="comparison"><thead><tr><th>算法</th><th>代价</th><th>扩展数</th><th>Open 峰值</th><th>耗时 / ms</th></tr></thead><tbody>'+[['A*',a],['UCS',u]].map(([name,r])=>`<tr><td>${name}</td><td>${r.found?fmt(r.cost):'不可达'}</td><td>${r.expanded}</td><td>${r.peak}</td><td>${r.elapsedMs.toFixed(3)}</td></tr>`).join('')+`</tbody></table><div class="status-text">最短路代价核对：<b>${a.found===u.found&&(!a.found||Math.abs(a.cost-u.cost)<1e-8)?'一致':'不一致'}</b>。耗时受浏览器与系统负载影响。</div>`;};
$('export').onclick=()=>{compute();const blob=new Blob([JSON.stringify({map,options:{diagonal:$('moves').value==='8'},result:{...result,steps:undefined}},null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='astar-experiment.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};render();
