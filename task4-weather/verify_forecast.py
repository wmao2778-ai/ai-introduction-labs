"""只有预测已冻结后才读取目标日实测；核验不改变模型和预测文件。"""
from pathlib import Path
import argparse
import json
import hashlib
from observations import read_csv,parse_time

BASE=Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--actual',required=True);args=parser.parse_args()
    forecast_file=BASE/'results/forecast.json'
    if not forecast_file.exists():raise RuntimeError('必须先运行训练并冻结预测文件，才能核验目标日实测')
    frozen_hash=hashlib.sha256(forecast_file.read_bytes()).hexdigest()
    forecast=json.loads(forecast_file.read_text(encoding='utf-8'));target=parse_time(forecast['target'])
    rows,provenance=read_csv(args.actual)
    match=[r for r in rows if r['timestamp']==target]
    if len(match)!=1:raise ValueError('没有唯一、精确匹配的 15:00 实测。禁止用临近时刻或日平均冒充。')
    actual=match[0]
    result={"target":target.isoformat(),"forecastSha256":frozen_hash,"source":provenance,
            "actualFileName":Path(args.actual).name,"actualFileSha256":hashlib.sha256(Path(args.actual).read_bytes()).hexdigest(),"comparison":{}}
    for key,value in forecast['prediction'].items():
        observed=actual.get(key)
        result['comparison'][key]={"prediction":value,"actual":observed,"absoluteError":abs(value-observed) if observed is not None else None}
    (BASE/'results/verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    assert hashlib.sha256(forecast_file.read_bytes()).hexdigest()==frozen_hash
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
