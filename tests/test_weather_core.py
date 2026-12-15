import importlib.util
from pathlib import Path
from datetime import datetime, timedelta, timezone
import unittest
import tempfile
import numpy as np

ROOT=Path(__file__).resolve().parents[1]/'task4-weather'
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/(name+'.py'))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
N,O=load('network'),load('observations')


class WeatherTests(unittest.TestCase):
    def test_adam_learns_small_numeric_fixture(self):
        # 仅验证优化器能学习已知函数；不生成任何天气预测或实验成绩。
        x=np.linspace(-1,1,64)[:,None];y=x*x
        m=N.MLP([1,12,8,1],seed=18,l2=0)
        initial=np.mean((m.forward(x)-y)**2)
        m.fit(x,y,x,y,epochs=250,batch_size=16,seed=18,patience=300)
        final=np.mean((m.forward(x)-y)**2)
        self.assertLess(final,initial*.1)

    def test_gradient_matches_finite_difference(self):
        rng=np.random.default_rng(8);x=rng.normal(size=(4,3));y=rng.normal(size=(4,2));m=N.MLP([3,4,2],seed=5,l2=.003)
        _,gradient=m.loss_gradients(x,y)
        for name,index in [('W0',(1,2)),('b0',(1,)),('W1',(2,0)),('b1',(0,))]:
            old=m.parameters[name][index];eps=1e-5
            m.parameters[name][index]=old+eps;a=m.loss_gradients(x,y)[0]
            m.parameters[name][index]=old-eps;b=m.loss_gradients(x,y)[0]
            m.parameters[name][index]=old
            self.assertAlmostEqual((a-b)/(2*eps),gradient[name][index],places=5)

    def test_scaler_does_not_fit_query(self):
        s=N.Standardizer().fit([[1,2],[3,2]])
        np.testing.assert_allclose(s.transform([[100,2]]),[[98,0]])

    def test_timezone(self):
        self.assertEqual(O.parse_time('2026-01-15T07:00:00+00:00').hour,15)
        self.assertEqual(O.parse_time('15.01.2026 15:00').utcoffset(),timedelta(hours=8))

    def test_features_exclude_target_day(self):
        tz=timezone(timedelta(hours=8));rows=[]
        for day in range(1,9):
            for hour in [8,14,15,20,23]:
                rows.append({'timestamp':datetime(2026,1,day,hour,tzinfo=tz),'temp_c':float(day),'humidity_pct':50.})
        groups=O.daily_groups(rows)
        f=O.feature_vector(groups,datetime(2026,1,8).date(),7)
        self.assertNotIn(8.,f['x'][:28:4])
        self.assertLess(O.parse_time(f['lastObservation']),datetime(2026,1,8,tzinfo=tz))
        samples=O.build_samples(rows,7)
        self.assertEqual(samples[0]['timestamp'],'2026-01-08T15:00:00+08:00')

    def test_no_daily_mean_or_nearest_hour_target(self):
        tz=timezone(timedelta(hours=8));rows=[{'timestamp':datetime(2026,1,d,h,tzinfo=tz),'temp_c':10.,'humidity_pct':50.} for d in range(1,10) for h in [8,11,14,17,20]]
        self.assertEqual(O.build_samples(rows,7),[])

    def test_rp5_header_duplicates_and_missing_humidity(self):
        source='# RP5 teaching parser fixture\n"当地时间";"T";"U"\n"14.01.2026 15:00";"10";"80"\n"14.01.2026 15:00";"11";""\n"invalid";"5";"50"\n'
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'sample.csv';path.write_text(source,encoding='utf-8')
            rows,meta=O.read_csv(path)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['temp_c'],11)
        self.assertIsNone(rows[0]['humidity_pct'])
        self.assertEqual(meta['skipped'],1)


if __name__=='__main__':unittest.main(verbosity=2)
