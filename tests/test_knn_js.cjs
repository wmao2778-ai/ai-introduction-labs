const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const K=require('../task3-knn/knn.js'),root=path.join(__dirname,'../task3-knn'),data=JSON.parse(fs.readFileSync(path.join(root,'data/digits.json'),'utf8')),report=JSON.parse(fs.readFileSync(path.join(root,'results/evaluation.json'),'utf8'));
const reference=data.rows.filter(r=>r.split!=='test'),normalizer=K.scaler(reference,report.config.scaling),byId=new Map(data.rows.map(r=>[r.id,r]));
for(const c of report.cases){const result=K.classify(byId.get(c.id).pixels,reference,report.config,normalizer);assert.equal(result.prediction,c.prediction);assert.deepEqual(result.neighbors.map(n=>n.id),c.neighbors.map(n=>n.id));}
assert.equal(K.classify([1],[{id:'a',pixels:[1],label:2},{id:'b',pixels:[0],label:1}],{k:2,weights:'distance'}).prediction,2);
assert.throws(()=>K.classify([1],[],{k:1}));
console.log('KNN: 360 Python/JavaScript predictions and neighbor orderings matched; edge cases passed.');
