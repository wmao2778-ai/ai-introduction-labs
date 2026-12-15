/* 浏览器 KNN：距离与投票独立实现，与 Python 结果进行一致性验证。 */
(function(root){'use strict';
function scaler(rows,mode='none'){
  if(!rows.length)throw Error('参考集不能为空');const d=rows[0].pixels.length;
  const mean=Array(d).fill(0),scale=Array(d).fill(1);
  if(mode==='standard'){for(let j=0;j<d;j++){mean[j]=rows.reduce((s,r)=>s+r.pixels[j],0)/rows.length;const sd=Math.sqrt(rows.reduce((s,r)=>s+(r.pixels[j]-mean[j])**2,0)/rows.length);scale[j]=sd<1e-12?1:sd;}}
  else if(mode!=='none')throw Error('未知缩放方式');return {mean,scale};
}
function classify(pixels,rows,config,normalizer=null){
  const {k=3,metric='euclidean',weights='uniform',scaling='none'}=config;
  if(!rows.length||!Number.isInteger(k)||k<1||k>rows.length)throw Error('K 必须在参考集大小范围内');
  if(!['euclidean','manhattan'].includes(metric)||!['uniform','distance'].includes(weights))throw Error('未知参数');
  if(pixels.some(x=>!Number.isFinite(x)))throw Error('像素必须为有限数');
  const norm=normalizer||scaler(rows,scaling),neighbors=rows.map((row,index)=>{
    if(row.pixels.length!==pixels.length)throw Error('输入维度不匹配');let distance=0;
    for(let j=0;j<pixels.length;j++){const delta=(pixels[j]-row.pixels[j])/norm.scale[j];distance+=metric==='euclidean'?delta*delta:Math.abs(delta);}
    return {id:row.id,label:row.label,distance:metric==='euclidean'?Math.sqrt(distance):distance,index,pixels:row.pixels};
  }).sort((a,b)=>a.distance-b.distance||a.index-b.index).slice(0,k);
  const votes=Array(10).fill(0),zero=neighbors.some(n=>n.distance<=1e-12);
  for(const n of neighbors){if(weights==='distance'&&zero&&n.distance>1e-12)continue;votes[n.label]+=weights==='uniform'||zero?1:1/n.distance;}
  const maximum=Math.max(...votes),prediction=votes.indexOf(maximum),total=votes.reduce((a,b)=>a+b,0);
  return {prediction,neighbors,votes,share:maximum/total,zeroDistance:zero};
}
const api={scaler,classify};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.KNN=api;
})(typeof window!=='undefined'?window:globalThis);
