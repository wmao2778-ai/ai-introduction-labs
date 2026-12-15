"""NumPy 手写 MLP：ReLU、反向传播、Adam、早停。无深度学习库依赖。"""
import copy
import numpy as np


class Standardizer:
    def fit(self, x):
        x = np.asarray(x, dtype=float)
        self.median = np.nanmedian(x, axis=0)
        self.median = np.nan_to_num(self.median, nan=0.0)
        filled = np.where(np.isfinite(x), x, self.median)
        self.mean = filled.mean(axis=0)
        self.scale = filled.std(axis=0)
        self.scale[self.scale < 1e-8] = 1.0
        return self

    def transform(self, x):
        x = np.asarray(x, dtype=float)
        return (np.where(np.isfinite(x), x, self.median) - self.mean) / self.scale

    def inverse(self, x):
        return np.asarray(x) * self.scale + self.mean

    def export(self):
        return {key: getattr(self, key).tolist() for key in ["median", "mean", "scale"]}


class MLP:
    def __init__(self, sizes, seed=2026, l2=1e-4):
        if len(sizes) < 2 or any(s < 1 for s in sizes):
            raise ValueError("网络维度必须为正整数")
        self.sizes, self.l2 = list(sizes), l2
        rng = np.random.default_rng(seed)
        self.parameters = {}
        for i, (n_in, n_out) in enumerate(zip(sizes[:-1], sizes[1:])):
            self.parameters[f"W{i}"] = rng.normal(0, np.sqrt(2 / n_in), (n_in, n_out))
            self.parameters[f"b{i}"] = np.zeros(n_out)

    def forward(self, x, cache=False):
        activations, pre = [np.asarray(x, float)], []
        layers = len(self.sizes) - 1
        for i in range(layers):
            z = activations[-1] @ self.parameters[f"W{i}"] + self.parameters[f"b{i}"]
            pre.append(z)
            activations.append(np.maximum(z, 0) if i < layers - 1 else z)
        return (activations[-1], (activations, pre)) if cache else activations[-1]

    def loss_gradients(self, x, y):
        prediction, (activations, pre) = self.forward(x, cache=True)
        error = prediction - y
        loss = float(np.mean(error ** 2))
        delta = 2 * error / error.size
        gradients = {}
        for i in reversed(range(len(self.sizes) - 1)):
            w = self.parameters[f"W{i}"]
            loss += self.l2 * float(np.sum(w ** 2))
            gradients[f"W{i}"] = activations[i].T @ delta + 2 * self.l2 * w
            gradients[f"b{i}"] = delta.sum(axis=0)
            if i:
                delta = (delta @ w.T) * (pre[i - 1] > 0)
        return loss, gradients

    def export(self):
        return {"sizes": self.sizes, "l2": self.l2, "parameters": {k: v.tolist() for k, v in self.parameters.items()}}

    def fit(self, x, y, x_val, y_val, epochs=600, batch_size=32, rate=1e-3, patience=60, seed=2026, target_scaler=None, restore_best=True):
        rng = np.random.default_rng(seed)
        first = {k: np.zeros_like(v) for k, v in self.parameters.items()}
        second = {k: np.zeros_like(v) for k, v in self.parameters.items()}
        best = copy.deepcopy(self.parameters)
        best_score, best_epoch, updates, wait = float("inf"), 0, 0, 0
        trace = []
        for epoch in range(1, epochs + 1):
            order = rng.permutation(len(x))
            for start in range(0, len(x), batch_size):
                indices = order[start:start + batch_size]
                _, gradients = self.loss_gradients(x[indices], y[indices])
                norm = np.sqrt(sum(float(np.sum(g * g)) for g in gradients.values()))
                clip = min(1.0, 5.0 / max(norm, 1e-12))
                updates += 1
                for key in self.parameters:
                    gradient = gradients[key] * clip
                    first[key] = .9 * first[key] + .1 * gradient
                    second[key] = .999 * second[key] + .001 * gradient * gradient
                    m = first[key] / (1 - .9 ** updates)
                    v = second[key] / (1 - .999 ** updates)
                    self.parameters[key] -= rate * m / (np.sqrt(v) + 1e-8)
            val_pred = self.forward(x_val)
            if target_scaler is not None:
                raw_pred, raw_true = target_scaler.inverse(val_pred), target_scaler.inverse(y_val)
                score = float(np.mean(np.abs(raw_pred[:, 0] - raw_true[:, 0])))
            else:
                score = float(np.mean(np.abs(val_pred[:, 0] - y_val[:, 0])))
            if epoch == 1 or epoch % 5 == 0:
                trace.append({"epoch": epoch, "trainMSE": float(np.mean((self.forward(x) - y) ** 2)),
                              "validationMSE": float(np.mean((val_pred - y_val) ** 2)), "validationTempMAE": score})
            if score < best_score - 1e-5:
                best_score, best_epoch, wait = score, epoch, 0
                best = copy.deepcopy(self.parameters)
            else:
                wait += 1
            if wait >= patience:
                break
        if restore_best:
            self.parameters = best
        return {"trace": trace, "bestEpoch": best_epoch, "bestValidationTempMAE": best_score, "epochsRun": epoch}
