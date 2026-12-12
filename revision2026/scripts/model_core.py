"""Consolidated core model, reproducing notebooks 02/05/04 exactly. -I safe."""
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_ROOT = _os.path.abspath(_os.path.join(_HERE, "..", ".."))
_DATA = _os.path.join(_ROOT, "data")
_RES  = _os.path.join(_HERE, "..", "results")
_FIG  = _os.path.join(_HERE, "..", "figures")
_os.makedirs(_RES, exist_ok=True); _os.makedirs(_FIG, exist_ok=True)
def _rj(name): return _os.path.join(_RES, name)
def _fj(name): return _os.path.join(_FIG, name)
def _dj(name): return _os.path.join(_DATA, name)

import itertools, json, math
import numpy as np, pandas as pd

TASKS_CSV = _dj("tasks.csv")
QP_JSON   = _dj("queue_params.json")

df = pd.read_csv(TASKS_CSV)
TIDS = df["task_id"].tolist()
tau  = df["pre_ai_hours"].to_numpy(float)      # g_i = tau_i
v    = df["verification_hours"].to_numpy(float)
sev  = df["error_severity"].to_numpy(float)
e    = sev / 5.0
cap  = np.where(df["accountability_constraint"] == 1, 0.5, 1.0)

LAM, K = 0.30, 0.6
W_BASE = dict(c_H=0.4, w_h=0.25, w_e=5.0)
LEVELS = (0.0, 0.25, 0.5, 0.75, 1.0)

def build_X(levels=LEVELS):
    return np.array(list(itertools.product(*[[l for l in levels if l <= cap[i]] for i in range(len(TIDS))])))

def best_at_f(f, X, c_H=0.4, w_h=0.25, w_e=5.0, lam=LAM, k=K):
    H = ((1 - X) * tau).sum(1)
    V = (X * v).sum(1)
    P = (e * X**2).sum(1)
    ES = H + V * (1 + k * f)
    c = np.floor(lam * ES) + 1          # current (as-published) staircase
    Z = c_H * c + w_h * ES + w_e * P / (1 + f)
    j = int(Z.argmin())
    return float(Z[j]), int(c[j]), X[j], float(ES[j])

def solve(X, FS=None, **w):
    if FS is None: FS = np.round(np.arange(0, 12.0001, 0.05), 2)
    env = [best_at_f(f, X, **w) for f in FS]
    j = int(np.argmin([r[0] for r in env]))
    return float(FS[j]), env[j], env, FS

if __name__ == "__main__":
    X = build_X()
    print("X grid size:", X.shape)
    f_star, (z, c, x, es), env, FS = solve(X, **W_BASE)
    print(f"BASELINE  f*={f_star:.2f}  c*={c}  Z*={z:.4f}  E[S]={es:.3f}")
    print("x* =", dict(zip(TIDS, [round(float(xi),3) for xi in x])))
    rho = LAM*es/c
    print(f"utilisation rho = lam*E[S]/c = {LAM}*{es:.3f}/{c} = {rho:.4f}")
    # task-level convex interior solution
    x_cvx = np.minimum(np.clip((tau - v)/(2*e), 0, 1), cap)
    print("task-level convex x* =", dict(zip(TIDS,[round(float(xi),3) for xi in x_cvx])))
