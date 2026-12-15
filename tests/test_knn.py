import importlib.util
from pathlib import Path
import unittest
import numpy as np

BASE=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('knn_experiment',BASE/'task3-knn/experiment.py')
K=importlib.util.module_from_spec(spec)
spec.loader.exec_module(K)


class KNNTests(unittest.TestCase):
    def test_distances(self):
        np.testing.assert_allclose(K.distance_matrix([[0,0]],[[3,4]]),[[5]])
        np.testing.assert_allclose(K.distance_matrix([[0,0]],[[3,4]],'manhattan'),[[7]])

    def test_zero_distances_override_nonzero(self):
        label,votes=K.vote([1,1,0],[0,0,10],'distance')
        self.assertEqual(label,1)
        self.assertEqual(votes[0],0)

    def test_tie_is_smallest_label(self):
        self.assertEqual(K.vote([7,2],[1,1])[0],2)

    def test_scaler_is_fitted_to_reference_only(self):
        scaler=K.fit_scaler([[1,2],[3,2]],'standard')
        self.assertEqual(scaler['mean'],[2,2])
        self.assertEqual(scaler['scale'],[1,1])
        np.testing.assert_allclose(K.transform([[100,2]],scaler),[[98,0]])

    def test_invalid_k(self):
        with self.assertRaises(ValueError):K.infer_from_distances(np.array([[1,2]]),[0,1],3,'uniform')

    def test_metrics(self):
        result=K.evaluate([0,0,1,1],[0,1,1,1],2)
        self.assertEqual(result['accuracy'],.75)
        self.assertEqual(result['matrix'],[[1,1],[0,2]])


if __name__=='__main__':unittest.main(verbosity=2)
