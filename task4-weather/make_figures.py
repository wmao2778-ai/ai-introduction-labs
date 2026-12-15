"""只从实际运行结果绘图，图表不替代项目界面截图。"""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

BASE=Path(__file__).resolve().parent
for font in ['C:/Windows/Fonts/msyh.ttc','C:/Windows/Fonts/simhei.ttf']:
    if Path(font).exists():
        font_manager.fontManager.addfont(font);plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name();break
plt.rcParams['axes.unicode_minus']=False


def main():
    e=json.loads((BASE/'results/evaluation.json').read_text(encoding='utf-8'))
    folder=BASE/'results/figures';folder.mkdir(exist_ok=True)
    runs=e['selected']['runs']
    fig,axes=plt.subplots(1,3,figsize=(12,3.4),layout='constrained')
    for ax,run in zip(axes,runs):
        trace=run['trace'];epochs=[r['epoch'] for r in trace]
        ax.plot(epochs,[r['trainMSE'] for r in trace],color='#087e8b',label='训练 MSE')
        ax.plot(epochs,[r['validationMSE'] for r in trace],color='#8569b7',label='验证 MSE')
        ax.axvline(run['bestEpoch'],ls=':',color='#a1a7ad')
        ax.set(title=f"种子 {run['seed']}，最佳 epoch={run['bestEpoch']}",xlabel='epoch',ylabel='标准化目标 MSE');ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.suptitle('选定结构的初次训练与早停记录');fig.savefig(folder/'training.png',dpi=180);plt.close(fig)
    rows=e['calibrationRows'];x=np.arange(len(rows));fig,axes=plt.subplots(2,1,figsize=(9,5.4),sharex=True,layout='constrained')
    for i,ax in enumerate(axes):
        ax.plot(x,[r['actual'][i] for r in rows],color='#7d8991',label='实测',marker='o',markersize=3)
        ax.plot(x,[r['prediction'][i] for r in rows],color='#087e8b',label='MLP 集成预测',marker='o',markersize=3)
        ax.set_ylabel('气温 / °C' if i==0 else '湿度 / %');ax.grid(alpha=.2);ax.legend(fontsize=9,ncol=2)
    ticks=list(range(0,len(rows),5))+[len(rows)-1];axes[-1].set_xticks(ticks,[rows[i]['date'][5:] for i in ticks])
    fig.suptitle('2025-12-16 至 2026-01-14：逐日滚动校准回测');fig.savefig(folder/'calibration.png',dpi=180);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(8,3.4),layout='constrained')
    for i,ax in enumerate(axes):
        values=[e['neuralOnSameBaselineDates']['mae'][i],e['persistenceBaseline']['mae'][i]]
        bars=ax.bar(['MLP 集成','前日 15:00 持续性'],values,color=['#087e8b','#aab3bc'],width=.55)
        ax.bar_label(bars,fmt='%.2f',padding=3);ax.set_ylim(0,max(values)*1.2);ax.set_ylabel('MAE / °C' if i==0 else 'MAE / 百分点');ax.grid(axis='y',alpha=.2)
    fig.suptitle('共同 30 天的校准误差比较');fig.savefig(folder/'baseline.png',dpi=180);plt.close(fig)
    print(folder)


if __name__=='__main__':main()
