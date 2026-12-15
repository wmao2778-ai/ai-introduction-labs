'use strict';
const $=id=>document.getElementById(id),weather=window.WEATHER_RESULTS;
const fmt=x=>Number.isFinite(x)?x.toFixed(2):'—';
const text=(id,value)=>$(id).textContent=value;
function chart(id,series,labels,yTitle){
  const w=580,h=280,left=56,right=560,top=24,bottom=225;
  const values=series.flatMap(s=>s.values).filter(Number.isFinite);if(!values.length)return;
  let lo=Math.min(...values),hi=Math.max(...values),pad=Math.max((hi-lo)*.1,.1);lo-=pad;hi+=pad;
  const n=Math.max(...series.map(s=>s.values.length)),xx=i=>left+(right-left)*i/Math.max(1,n-1),yy=v=>bottom-(v-lo)/(hi-lo)*(bottom-top);
  $(id).innerHTML=`<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${yTitle}"><text x="${left}" y="14" font-size="12" fill="#68778a">${yTitle}</text>${Array.from({length:5},(_,i)=>{const v=lo+(hi-lo)*i/4;return `<line x1="${left}" y1="${yy(v)}" x2="${right}" y2="${yy(v)}" stroke="#e7ebef"/><text x="48" y="${yy(v)+4}" text-anchor="end" font-size="12" fill="#68778a">${fmt(v)}</text>`;}).join('')}${series.map(s=>`<polyline fill="none" stroke="${s.color}" stroke-width="2.5" ${s.dash?'stroke-dasharray="6 4"':''} points="${s.values.map((v,i)=>`${xx(i)},${yy(v)}`).join(' ')}"/>`).join('')}${[0,Math.floor((n-1)/2),n-1].filter((v,i,a)=>a.indexOf(v)===i).map(i=>`<text x="${xx(i)}" y="252" text-anchor="middle" font-size="12" fill="#68778a">${labels[i]}</text>`).join('')}</svg>`;
}
function table(id,head,rows){$(id).innerHTML='<table><thead><tr>'+head.map(x=>`<th>${x}</th>`).join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>`<td>${x}</td>`).join('')+'</tr>').join('')+'</tbody></table>';}
function render(){
 if(!weather?.ready){text('pending-message',weather?.message||'缺少实验结果文件，请先运行训练与结果导出。');return;}
 $('pending').hidden=true;$('ready').hidden=false;text('state','真实历史数据回测');
 const f=weather.forecast,e=weather.evaluation,s=e.selected,targets=e.targets;
 $('forecast').innerHTML=targets.map(k=>{const unit=k==='temp_c'?'°C':'%',name=k==='temp_c'?'气温':'相对湿度',range=f.empirical80PercentInterval[k];return `<p class="eyebrow">${name}</p><div class="forecast-value">${fmt(f.prediction[k])}<small style="font-size:24px"> ${unit}</small></div><p class="forecast-sub">经验 80% 区间：${fmt(range[0])}–${fmt(range[1])} ${unit}</p>`;}).join('')+'<p class="forecast-sub">'+f.intervalNote+'</p>';
 const input=4*s.lookbackDays+10,sizes=[input,...s.hidden,targets.length];
 $('architecture').innerHTML=sizes.map((n,i)=>`<div class="layer"><b>${n}</b><small>${i===0?'输入特征':i===sizes.length-1?'线性输出':'ReLU 隐层'}</small></div>`).join('<span aria-hidden="true">→</span>');
 text('model-description',`过去 ${s.lookbackDays} 个完整日期的气温统计、湿度及前一天分时观测，加上年内周期特征。Adam 学习率 0.001，批量 32，L2=${s.l2}；3 个固定随机种子的网络平均输出。`);
 text('boundaries',`观测范围：${e.firstRetainedObservation} 至 ${e.lastRetainedObservation}。训练：${s.trainRows} 天，日期早于 ${e.config.validation_start}；验证：${s.validationRows} 天，至 ${e.config.calibration_start} 前；校准：${s.calibrationRows} 天，至 2026-01-14。结构与训练轮数在验证集确定后，用训练+验证段固定轮数重训。预测输入最后观测：${f.lastInputObservation}。目标日观测用于训练：${f.usedTargetDayObservation?'是（需检查）':'否'}。`);
 $('seed').innerHTML=s.runs.map(r=>`<option value="${r.seed}">${r.seed}</option>`).join('');
 function loss(){const run=s.runs.find(r=>String(r.seed)===$('seed').value);chart('loss-chart',[{values:run.trace.map(t=>t.trainMSE),color:'#087e8b'},{values:run.trace.map(t=>t.validationMSE),color:'#7d6eaa',dash:true}],run.trace.map(t=>t.epoch),'标准化 MSE');}
 $('seed').onchange=loss;loss();
 chart('calibration-chart',[{values:e.calibrationRows.map(r=>r.actual[0]),color:'#a0a8b0'},{values:e.calibrationRows.map(r=>r.prediction[0]),color:'#087e8b'}],e.calibrationRows.map(r=>r.date.slice(5)),'15:00 气温 / °C');
 const baselineRows=[];for(let i=0;i<targets.length;i++)for(const [name,m] of [['MLP 集成',e.neuralOnSameBaselineDates],['前一天 15:00',e.persistenceBaseline]])if(m)baselineRows.push([name,targets[i]==='temp_c'?'气温 / °C':'湿度 / %',m.n,fmt(m.mae[i]),fmt(m.rmse[i])]);
 table('baseline',['方法','目标','共同日期数','MAE','RMSE'],baselineRows);
 table('trials',['窗口 / 天','隐层','验证气温 MAE / °C','最佳 epoch（3 次）'],e.trials.map(t=>[t.lookbackDays,t.hidden.join(' → '),fmt(t.validation.mae[0]),t.runs.map(r=>r.bestEpoch).join(' / ')]));
 if(weather.verification){const v=weather.verification;table('verification',['目标','预测','实测','绝对误差'],Object.entries(v.comparison).map(([k,r])=>[k==='temp_c'?'气温 / °C':'湿度 / %',fmt(r.prediction),fmt(r.actual),fmt(r.absoluteError)]));}else text('verification','预测已冻结，尚未读取目标时刻实测。核验结果生成后再显示误差。');
 text('provenance',JSON.stringify({stationSource:weather.stationSource||'尚未补充站点来源说明',source:e.source,retainedRows:e.retainedRows,historySha256:f.historySha256,modelSha256:f.modelSha256},null,2));$('provenance').style.whiteSpace='pre-wrap';
 $('export').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(f,null,2)],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download='hangzhou-20260115-1500-forecast.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
}
render();
