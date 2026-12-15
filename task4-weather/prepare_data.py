"""将实际下载的 RP5 ZSHC 历史档案转成规范 CSV，并保留来源和文件指纹。"""
from pathlib import Path
import csv
import gzip
import hashlib
import json
from observations import read_csv,parse_time

BASE=Path(__file__).resolve().parent
RAW=BASE/'data/rp5_ZSHC_20190101_20260114.csv.gz'
URL='https://a2.rp5.ru/download/files.metar/ZS/ZSHC.01.01.2019.14.01.2026.1.0.0.cn.utf8.00000000.csv.gz'


def main():
    original=gzip.decompress(RAW.read_bytes()).decode('utf-8-sig')
    header=[line for line in original.splitlines() if line.startswith('#')]
    if 'METAR=ZSHC' not in original[:1000]:raise ValueError('原始文件未标明 ZSHC，不能误用其他站点')
    rows,quality=read_csv(RAW)
    cutoff=parse_time('2026-01-14T23:59:59+08:00')
    if not rows or rows[-1]['timestamp']>cutoff:raise ValueError('历史档案含截止时间以后的观测')
    target=BASE/'data/history.csv'
    with target.open('w',encoding='utf-8',newline='') as stream:
        writer=csv.writer(stream);writer.writerow(['timestamp','temp_c','humidity_pct'])
        for row in rows:writer.writerow([row['timestamp'].isoformat(),row['temp_c'],'' if row['humidity_pct'] is None else row['humidity_pct']])
    exact=sum((r['timestamp'].hour,r['timestamp'].minute,r['timestamp'].second)==(15,0,0) for r in rows)
    source={'provider':'Reliable Prognosis / rp5.ru','station':'杭州市(机场) METAR','icao':'ZSHC','rp5StationId':5248,
            'coordinates':{'latitude':30.233333333333,'longitude':120.43333333333,'source':'RP5 页面见地图 onclick 的坐标'},
            'archiveUrl':'https://rp5.ru/METAR杭州市(机场)历史天气_',
            'downloadUrl':URL,'requestedStart':'2019-01-01','requestedEnd':'2026-01-14','timezone':'UTC+08:00',
            'nominalIntervalMinutes':30,'timezoneEvidence':'RP5 下载表单 f_time_zone_add=8；导出表头为当地时间',
            'rawHeader':header,'quality':quality,'exact15Labels':exact,
            'firstObservation':rows[0]['timestamp'].isoformat(),'lastObservation':rows[-1]['timestamp'].isoformat(),
            'rawSha256':hashlib.sha256(RAW.read_bytes()).hexdigest(),'normalizedSha256':hashlib.sha256(target.read_bytes()).hexdigest(),
            'note':'使用老师指定 RP5 页面所链接的机场 METAR 档案；不是把普通站 58457 的三小时观测改称 15:00。'}
    (BASE/'data/source.json').write_text(json.dumps(source,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'rows':len(rows),'exact15Labels':exact,'first':source['firstObservation'],'last':source['lastObservation'],'skipped':quality['skipped']},ensure_ascii=False))


if __name__=='__main__':main()
