"""将已生成的真实实验结果导出为离线网页数据；缺少预测时只显示未完成状态。"""
from pathlib import Path
import hashlib
import json

BASE=Path(__file__).resolve().parent


def main():
    config=json.loads((BASE/'config.json').read_text(encoding='utf-8'))
    result={'ready':False,'config':config,'message':'等待真实 RP5 历史观测，尚未训练或生成天气预测。'}
    folder=BASE/'results'
    required=['forecast','evaluation']
    if all((folder/(name+'.json')).exists() for name in required):
        result.update({name:json.loads((folder/(name+'.json')).read_text(encoding='utf-8')) for name in required})
        result['ready']=True
        result['message']='已生成真实历史回测结果。'
        verification=folder/'verification.json'
        if verification.exists():
            verified=json.loads(verification.read_text(encoding='utf-8'))
            current=hashlib.sha256((folder/'forecast.json').read_bytes()).hexdigest()
            if verified['forecastSha256']!=current:
                raise ValueError('预测文件已改变，旧核验结果失效，必须重新运行 verify_forecast.py')
            result['verification']=verified
        source=BASE/'data/source.json'
        if source.exists():result['stationSource']=json.loads(source.read_text(encoding='utf-8'))
    (BASE/'results-bundle.js').write_text('/* bundle_results.py 从实际结果导出；没有模拟天气数值 */\nwindow.WEATHER_RESULTS='+json.dumps(result,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
    print('ready='+str(result['ready']))


if __name__=='__main__':main()
