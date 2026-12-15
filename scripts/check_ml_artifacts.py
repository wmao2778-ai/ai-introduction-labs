"""核对已交付模型、数据、预测、实测核验的指纹及导出模型的数值一致性。"""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'task4-weather'
sys.path.insert(0,str(BASE))
from observations import read_csv,parse_time,daily_groups,feature_vector


def get(name):return json.loads((BASE/name).read_text(encoding='utf-8'))
def sha(name):return hashlib.sha256((BASE/name).read_bytes()).hexdigest()


def main():
    source=get('data/source.json');f=get('results/forecast.json');v=get('results/verification.json');audit=get('results/freeze-audit.json');model=get('results/model.json')
    assert sha('data/rp5_ZSHC_20190101_20260114.csv.gz')==source['rawSha256']
    assert sha('data/history.csv')==source['normalizedSha256']==f['historySha256']
    assert sha('results/model.json')==f['modelSha256']==audit['modelSha256']
    assert sha('results/forecast.json')==v['forecastSha256']==audit['forecastSha256']
    assert sha('data/'+v['actualFileName'])==v['actualFileSha256']
    rows,_=read_csv(BASE/'data/history.csv');cutoff=parse_time(f['observationCutoff'])
    assert all(r['timestamp']<=cutoff for r in rows)
    query=feature_vector(daily_groups(rows),parse_time(f['target']).date(),f['selectedConfig']['lookbackDays'])
    assert query['lastObservation']==f['lastInputObservation']
    scaler=model['inputScaler'];x=np.asarray([query['x']]);x=(np.where(np.isfinite(x),x,scaler['median'])-scaler['mean'])/scaler['scale']
    predicted=[]
    for net in model['models']:
        a=x.copy();parameters=net['parameters'];layers=len(net['sizes'])-1
        for i in range(layers):
            a=a@np.asarray(parameters[f'W{i}'])+np.asarray(parameters[f'b{i}'])
            if i<layers-1:a=np.maximum(a,0)
        predicted.append(a[0]*np.asarray(model['targetScaler']['scale'])+np.asarray(model['targetScaler']['mean']))
    point=np.mean(predicted,axis=0)
    for i,k in enumerate(model['targets']):
        value=float(np.clip(point[i],0,100)) if k=='humidity_pct' else point[i]
        np.testing.assert_allclose(value,f['prediction'][k],atol=1e-10,rtol=0)
    print('Weather artifacts: source/model/frozen forecast hashes and exported-model inference match.')


if __name__=='__main__':main()
