"""真实观测训练与盲测预测。没有历史文件或精确 15:00 标签则明确终止。"""
from pathlib import Path
from datetime import datetime, timedelta
import argparse
import hashlib
import json
import numpy as np
from network import MLP, Standardizer
from observations import read_csv, parse_time, build_samples, daily_groups, feature_vector

BASE=Path(__file__).resolve().parent


def metrics(actual,predicted):
    actual,predicted=np.asarray(actual),np.asarray(predicted)
    return {"mae":np.mean(np.abs(actual-predicted),axis=0).tolist(),
            "rmse":np.sqrt(np.mean((actual-predicted)**2,axis=0)).tolist(),"n":len(actual)}


def humidity_clip(values,has_humidity):
    values=np.asarray(values).copy()
    if has_humidity:values[:,1]=np.clip(values[:,1],0,100)
    return values


def make_arrays(samples,has_humidity):
    target=[s["y"] if has_humidity else s["y"][:1] for s in samples]
    return np.asarray([s["x"] for s in samples],float),np.asarray(target,float)


def run(args):
    config=json.loads((BASE/'config.json').read_text(encoding='utf-8'))
    target=parse_time(config['target']);cutoff=parse_time(config['observation_cutoff'])
    if cutoff>=target:raise ValueError('观测截止时间必须早于预测目标')
    history=Path(args.history or BASE/config['history_file'])
    if not history.exists():raise FileNotFoundError(f'缺少真实历史数据：{history}。请先下载 RP5 观测。')
    all_rows,provenance=read_csv(history)
    source_start=parse_time(config['source_start'])
    rows=[r for r in all_rows if source_start<=r['timestamp']<=cutoff]
    if not rows:raise ValueError('截止时间前没有有效观测')
    days15=[r for r in rows if (r['timestamp'].hour,r['timestamp'].minute,r['timestamp'].second)==(15,0,0)]
    if len(days15)<200:raise ValueError('精确 15:00 标签不足 200 条；不能用 14:00、17:00 或日均气温冒充目标，请核对 RP5 逐小时档案。')
    has_humidity=sum(r['humidity_pct'] is not None for r in days15)/len(days15)>=.9
    targets=['temp_c','humidity_pct'] if has_humidity else ['temp_c']
    trials=[];winning=None
    for lookback in [7,14]:
        samples=build_samples(rows,lookback)
        if has_humidity:samples=[s for s in samples if s['y'][1] is not None]
        train=[s for s in samples if s['date']<config['validation_start']]
        validation=[s for s in samples if config['validation_start']<=s['date']<config['calibration_start']]
        calibration=[s for s in samples if config['calibration_start']<=s['date']<target.date().isoformat()]
        if min(len(train),len(validation),len(calibration))<15 or len(train)<300:
            raise ValueError(f'时间划分后的样本不足：train={len(train)}, val={len(validation)}, calibration={len(calibration)}')
        xt,yt=make_arrays(train,has_humidity);xv,yv=make_arrays(validation,has_humidity)
        xs,ys=Standardizer().fit(xt),Standardizer().fit(yt)
        for hidden in [(32,16),(64,32)]:
            predictions=[];logs=[]
            for seed in [2026,2027,2028]:
                model=MLP([xt.shape[1],*hidden,len(targets)],seed=seed,l2=1e-4)
                log=model.fit(xs.transform(xt),ys.transform(yt),xs.transform(xv),ys.transform(yv),epochs=args.epochs,seed=seed,target_scaler=ys)
                predictions.append(ys.inverse(model.forward(xs.transform(xv))))
                logs.append({"seed":seed,**log})
            ensemble=humidity_clip(np.mean(predictions,axis=0),has_humidity)
            score=metrics(yv,ensemble)
            trial={"lookbackDays":lookback,"hidden":list(hidden),"l2":1e-4,"validation":score,"runs":logs,
                   "trainRows":len(train),"validationRows":len(validation),"calibrationRows":len(calibration)}
            trials.append(trial)
            print(json.dumps({k:trial[k] for k in ['lookbackDays','hidden','validation']},ensure_ascii=False),flush=True)
            if winning is None or score['mae'][0]<winning['trial']['validation']['mae'][0]:
                winning={"trial":trial,"train":train,"validation":validation,"calibration":calibration,"samples":samples}
    selected=winning['trial'];development=winning['train']+winning['validation']
    xd,yd=make_arrays(development,has_humidity);xc,yc=make_arrays(winning['calibration'],has_humidity)
    xs,ys=Standardizer().fit(xd),Standardizer().fit(yd)
    target_features=feature_vector(daily_groups(rows),target.date(),selected['lookbackDays'])
    if target_features is None:raise ValueError('目标日前的输入窗口不完整')
    assert parse_time(target_features['lastObservation'])<=cutoff
    models=[];calibration_predictions=[];target_predictions=[]
    # 用已选最佳 epoch 在 train+validation 上固定步数重训；不以校准集早停或挑结构。
    for run in selected['runs']:
        model=MLP([xd.shape[1],*selected['hidden'],len(targets)],seed=run['seed'],l2=selected['l2'])
        model.fit(xs.transform(xd),ys.transform(yd),xs.transform(xd),ys.transform(yd),epochs=max(1,run['bestEpoch']),patience=args.epochs+1,seed=run['seed'],target_scaler=ys,restore_best=False)
        # 固定训练最后一步，而非用校准数据挑权重。fit 的监测仅针对 development 本身。
        calibration_predictions.append(ys.inverse(model.forward(xs.transform(xc))))
        target_predictions.append(ys.inverse(model.forward(xs.transform([target_features['x']])))[0])
        models.append(model.export())
    cal=humidity_clip(np.mean(calibration_predictions,axis=0),has_humidity)
    point=humidity_clip(np.mean(target_predictions,axis=0)[None,:],has_humidity)[0]
    by_date={s['date']:s for s in winning['samples']}
    baseline=[];baseline_actual=[];baseline_indices=[]
    for i,s in enumerate(winning['calibration']):
        previous=by_date.get((datetime.fromisoformat(s['date']).date()-timedelta(days=1)).isoformat())
        if previous:
            baseline.append(previous['y'] if has_humidity else previous['y'][:1]);baseline_actual.append(s['y'] if has_humidity else s['y'][:1])
            baseline_indices.append(i)
    residual=yc-cal
    lower,upper=np.quantile(residual,[.1,.9],axis=0)
    output=BASE/'results';output.mkdir(exist_ok=True)
    model_bundle={"models":models,"inputScaler":xs.export(),"targetScaler":ys.export(),"featureNames":target_features['names'],"targets":targets}
    model_path=output/'model.json';model_path.write_text(json.dumps(model_bundle,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    forecast={"target":target.isoformat(),"observationCutoff":cutoff.isoformat(),"lastInputObservation":target_features['lastObservation'],
              "prediction":{k:float(point[i]) for i,k in enumerate(targets)},
              "empirical80PercentInterval":{k:[float(point[i]+lower[i]),float(point[i]+upper[i])] for i,k in enumerate(targets)},
              "intervalNote":"来自时间靠后的校准段残差；时间序列非交换，不构成覆盖率保证。",
              "historySha256":hashlib.sha256(history.read_bytes()).hexdigest(),"modelSha256":hashlib.sha256(model_path.read_bytes()).hexdigest(),
              "selectedConfig":{k:selected[k] for k in ['lookbackDays','hidden','l2']},"usedTargetDayObservation":False}
    (output/'forecast.json').write_text(json.dumps(forecast,ensure_ascii=False,indent=2),encoding='utf-8')
    summary={"config":config,"source":provenance,"sourceTotalRows":len(all_rows),"retainedRows":len(rows),
             "firstRetainedObservation":rows[0]['timestamp'].isoformat(),"lastRetainedObservation":rows[-1]['timestamp'].isoformat(),
             "discardedAfterCutoff":sum(r['timestamp']>cutoff for r in all_rows),
             "discardedBeforeStart":sum(r['timestamp']<source_start for r in all_rows),"targets":targets,"trials":trials,
             "selected":selected,"calibration":metrics(yc,cal),"persistenceBaseline":metrics(baseline_actual,baseline) if baseline else None,
             "neuralOnSameBaselineDates":metrics(yc[baseline_indices],cal[baseline_indices]) if baseline_indices else None,
             "calibrationRows":[{"date":s['date'],"actual":s['y'] if has_humidity else s['y'][:1],"prediction":cal[i].tolist()} for i,s in enumerate(winning['calibration'])]}
    (output/'evaluation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({"forecast":forecast['prediction'],"calibration":summary['calibration']},ensure_ascii=False),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--history');parser.add_argument('--epochs',type=int,default=500)
    arguments=parser.parse_args()
    if arguments.epochs<1:parser.error('--epochs 必须为正整数')
    run(arguments)
