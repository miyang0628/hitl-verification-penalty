"""
Experiment A (R1-1, R2-2, R2-6): service-level-constrained joint re-optimisation.
Replaces c = floor(lam*E[S])+1 (allows rho->1) with staffing that satisfies
BOTH strict stability AND a waiting-time / utilisation service level, using an
Allen-Cunneen / KLB M/G/c waiting approximation. Re-optimise (x, c, f).
-I safe; stdlib + numpy + pandas only.
"""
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

import sys, json, math, itertools
sys.path.insert(0, _HERE)
import numpy as np, pandas as pd
import model_core as M

tau, v, e, cap, TIDS = M.tau, M.v, M.e, M.cap, M.TIDS
LAM, K = M.LAM, M.K

# Service-time coefficient of variation from the firm's scenario mixture (queue_params.json)
qp = json.load(open(_dj("queue_params.json")))
P_PRIME = qp["client_mix"]["prime_share"]
CS2 = qp["service_time_type_means"]["derived"]["CV"]**2   # ~0.666, matches sim C_S^2
print(f"Service-time C_S^2 = {CS2:.3f} (from firm scenario mixture)")

def erlang_c_wq(lam, mu, c):
    """Erlang-C mean wait for M/M/c; returns inf if unstable."""
    a = lam/mu; rho = a/c
    if rho >= 1: return float("inf")
    s = sum(a**n/math.factorial(n) for n in range(c))
    last = a**c/(math.factorial(c)*(1-rho))
    pw = last/(s+last)
    return pw/(c*mu - lam)

def wq_mgc(lam, ES, c, cs2=CS2):
    """Allen-Cunneen / KLB approx for M/G/c mean wait: Erlang-C * (1+cs2)/2 (c_A^2=1)."""
    return erlang_c_wq(lam, 1.0/ES, c) * (1.0 + cs2)/2.0

def min_c_servicelevel(lam, ES, rho_max=0.85, wq_max=None, cs2=CS2, c_hi=60):
    """Smallest integer c with rho<rho_max (strict stability guaranteed) AND Wq<=wq_max if given."""
    for c in range(1, c_hi+1):
        rho = lam*ES/c
        if rho >= rho_max:            # utilisation ceiling (implies strict stability)
            continue
        if wq_max is not None and wq_mgc(lam, ES, c, cs2) > wq_max:
            continue
        return c
    return c_hi

def best_at_f_SL(f, X, rho_max=0.85, wq_max=None, c_H=0.4, w_h=0.25, w_e=5.0,
                 w_w=0.0, lam=LAM, k=K, cs2=CS2):
    """Min over (x,c) at fixed f with a service-level staffing rule and optional waiting cost."""
    H = ((1 - X) * tau).sum(1)
    V = (X * v).sum(1)
    Pn = (e * X**2).sum(1)
    ES = H + V * (1 + k * f)
    best = None
    for j in range(len(X)):
        c = min_c_servicelevel(lam, ES[j], rho_max, wq_max, cs2)
        rho = lam*ES[j]/c
        wq  = wq_mgc(lam, ES[j], c, cs2)
        Z = c_H*c + w_h*ES[j] + w_e*Pn[j]/(1+f) + w_w*lam*wq   # waiting cost term optional
        if best is None or Z < best[0]:
            best = (float(Z), int(c), X[j], float(ES[j]), float(rho), float(wq))
    return best

def solve_SL(X, FS=None, **kw):
    if FS is None: FS = np.round(np.arange(0, 12.0001, 0.05), 2)
    env = [best_at_f_SL(f, X, **kw) for f in FS]
    j = int(np.argmin([r[0] for r in env]))
    return float(FS[j]), env[j], env, FS

if __name__ == "__main__":
    X = M.build_X()
    out = {}

    # --- Published baseline (for contrast): rho can hit 0.9987 ---
    f0,(z0,c0,x0,es0),_,_ = M.solve(X, **M.W_BASE)
    out["published_baseline"] = dict(f=f0, c=c0, ES=round(es0,3), rho=round(LAM*es0/c0,4),
                                     wq=round(wq_mgc(LAM,es0,c0),3), cost=round(z0,4))

    # --- (i) utilisation ceiling rho<=0.85, no explicit wait cost ---
    f1,(z1,c1,x1,es1,rho1,wq1),env1,_ = solve_SL(X, rho_max=0.85, **M.W_BASE)
    out["rho_cap_0.85"] = dict(f=f1, c=c1, ES=round(es1,3), rho=round(rho1,4), wq=round(wq1,3),
                               cost=round(z1,4), x=dict(zip(TIDS,[round(float(t),3) for t in x1])))

    # --- (ii) explicit waiting-time constraint Wq <= 8 h (one shift) + rho<0.9 strict ---
    f2,(z2,c2,x2,es2,rho2,wq2),env2,_ = solve_SL(X, rho_max=0.90, wq_max=8.0, **M.W_BASE)
    out["wq_cap_8h"] = dict(f=f2, c=c2, ES=round(es2,3), rho=round(rho2,4), wq=round(wq2,3),
                            cost=round(z2,4), x=dict(zip(TIDS,[round(float(t),3) for t in x2])))

    # --- (iii) waiting cost in the objective (w_w = 0.1 per case-hour of delay) ---
    f3,(z3,c3,x3,es3,rho3,wq3),env3,_ = solve_SL(X, rho_max=0.95, w_w=0.1, **M.W_BASE)
    out["wait_cost_objective"] = dict(f=f3, c=c3, ES=round(es3,3), rho=round(rho3,4), wq=round(wq3,3),
                                      cost=round(z3,4), x=dict(zip(TIDS,[round(float(t),3) for t in x3])))

    print(json.dumps(out, indent=2))
    json.dump(out, open(_rj("exp_A_servicelevel.json"),"w"), indent=2)
