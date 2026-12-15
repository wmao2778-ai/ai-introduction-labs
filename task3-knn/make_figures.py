"""以实际实验记录生成静态图，图片可用于报告，不冒充界面截图。"""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE=Path(__file__).resolve().parent
plt.rcParams['font.sans-serif']=['Microsoft YaHei','SimHei','DejaVu Sans']
plt.rcParams['axes.unicode_minus']=False


def main():
    result=json.loads((BASE/'results/evaluation.json').read_text(encoding='utf-8'))
    data=json.loads((BASE/'data/digits.json').read_text(encoding='utf-8'))
    out=BASE/'results/figures';out.mkdir(exist_ok=True)
    figure,axis=plt.subplots(figsize=(7.2,4.6),layout='constrained')
    for scaling,style in [('none','-'),('standard','--')]:
        for metric,color in [('euclidean','#6d47d7'),('manhattan','#05857f')]:
            values=[r for r in result['grid'] if r['scaling']==scaling and r['metric']==metric and r['weights']=='uniform']
            axis.plot([r['k'] for r in values],[r['accuracy']*100 for r in values],style+'o',color=color,label=('不标准化' if scaling=='none' else '逐像素标准化')+' / '+('欧氏' if metric=='euclidean' else '曼哈顿'))
    axis.set(xlabel='邻居数量 K',ylabel='验证准确率 (%)',title='预先固定的配置在验证集上的比较',xticks=[1,3,5,7,9]);axis.grid(alpha=.2);axis.legend(fontsize=9)
    figure.savefig(out/'validation.png',dpi=180);plt.close(figure)
    matrix=np.asarray(result['test']['matrix'])
    figure,axis=plt.subplots(figsize=(6.3,5.6),layout='constrained');im=axis.imshow(matrix,cmap='Purples')
    for i in range(10):
        for j in range(10):axis.text(j,i,str(matrix[i,j]),ha='center',va='center',fontsize=9,color='white' if matrix[i,j]>25 else '#30213d')
    axis.set(xticks=range(10),yticks=range(10),xlabel='预测类别',ylabel='真实类别',title=f"独立测试混淆矩阵，准确率 {result['test']['accuracy']:.2%}")
    figure.colorbar(im,ax=axis,shrink=.8);figure.savefig(out/'confusion.png',dpi=180);plt.close(figure)
    by_id={r['id']:r for r in data['rows']};wrong=[c for c in result['cases'] if not c['correct']]
    figure,axes=plt.subplots(1,len(wrong),figsize=(12,2.7),layout='constrained')
    for axis,case in zip(np.atleast_1d(axes),wrong):
        axis.imshow(np.asarray(by_id[case['id']]['pixels']).reshape(8,8),cmap='gray_r',vmin=0,vmax=16)
        axis.set_title(f"真实 {case['gold']} / 预测 {case['prediction']}\n{case['id']}",fontsize=9);axis.set_xticks([]);axis.set_yticks([])
    figure.suptitle('测试集全部误分类样本');figure.savefig(out/'errors.png',dpi=180);plt.close(figure)
    print('Saved validation, confusion and error figures from actual results.')


if __name__=='__main__':main()
