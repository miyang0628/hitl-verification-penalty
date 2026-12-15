"""
Experiment G (R1.5, R2.2): production-scale (12-reviewer) re-optimisation + sensitivity.
Vectorised staffing (fast). -I safe.
"""
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_ROOT = _os.path.abspath(_os.path.join(_HERE, "..", ".."))
_DATA = _os.path.join(_ROOT, "data")
_RES  = _os.path.join(_HERE, "..", "results")
_FIG  = _os.path.join(_HERE, "..", "figures")
_os.makedirs(_RES, exist_ok=True); _os.makedirs(_FIG, exist_ok=True)
def _rj(n): return _os.path.join(_RES, n)
def _fj(n): return _os.path.join(_FIG, n)

import sys, json, math, itertools
sys.path.insert(0, _HERE)
import numpy as np, pandas as pd
import model_core as M
from exp_A_servicelevel import CS2

tau, v0, e, cap, TIDS = M.tau, M.v.copy(), M.e, M.cap, M.TIDS
K = M.K
cH, wh, we = M.W_BASE["c_H"], M.W_BASE["w_h"], M.W_BASE["w_e"]
X = M.build_X()
FS = np.round(np.arange(0, 12.0001, 0.05), 2)

def erlang_c_wq(lam, mu, c):
    a=lam/mu; rho=a/c
    if rho>=1 or c<1: return float("inf")
    c=int(c); s=sum(a**n/math.factorial(n) for n in range(c))
    last=a**c/(math.factorial(c)*(1-rho))
    return (last/(s+last))/(c*mu-lam)

def wq_mgc(lam, ES, c, cs2=CS2):
    return erlang_c_wq(lam, 1.0/ES, c)*(1+cs2)/2.0

def min_c_vec(ES, lam, rho_max, c_hi=200):
    return np.clip(np.floor(lam*ES/rho_max)+1, 1, c_hi).astype(int)

def solve_vec(Xg, lam, rho_max=0.85, k=K, vvec=None, c_H=cH, w_h=wh, w_e=we):
    vv = v0 if vvec is None else vvec
    H=((1-Xg)*tau).sum(1); V=(Xg*vv).sum(1); Pn=(e*Xg**2).sum(1)
    best=None
    for f in FS:
        ES=H+V*(1+k*f)
        c=min_c_vec(ES,lam,rho_max)
        Z=c_H*c/lam + w_h*ES + w_e*Pn/(1+f)
        j=int(Z.argmin())
        if best is None or Z[j]<best[0]:
            best=(float(Z[j]),float(f),int(c[j]),float(ES[j]),Xg[j].copy(),float(lam*ES[j]/c[j]))
    z,f,c,es,x,rho=best
    return dict(f=round(f,2),c=int(c),ES=round(es,3),rho=round(rho,4),
                wq=round(wq_mgc(lam,es,c),3),cost=round(z,4),
                x=dict(zip(TIDS,[round(float(t),3) for t in x])))

out={}
LAM_PROD=1.8

# 1. production optima (rho cap only; wq target via post-check)
r = solve_vec(X, LAM_PROD, rho_max=0.85)
out["production_rho085"]=r
print(f"PROD rho<=0.85: f*={r['f']} c*={r['c']} ES={r['ES']} rho={r['rho']} Wq={r['wq']} Z={r['cost']}")
r90 = solve_vec(X, LAM_PROD, rho_max=0.90)
out["production_rho090"]=r90
print(f"PROD rho<=0.90: f*={r90['f']} c*={r90['c']} ES={r90['ES']} rho={r90['rho']} Wq={r90['wq']}")

# 2. staffing vs lambda
scale={}
print("\n-- staffing vs arrival rate (rho<=0.85) --")
for lam in [0.3,0.6,0.9,1.2,1.5,1.8,2.1]:
    rr=solve_vec(X,lam,rho_max=0.85)
    scale[f"lam_{lam}"]=dict(lam=lam,f=rr["f"],c=rr["c"],ES=rr["ES"],rho=rr["rho"],wq=rr["wq"])
    print(f"  lam={lam:4.1f} f*={rr['f']:5.2f} c*={rr['c']:3d} rho={rr['rho']:.3f} Wq={rr['wq']:7.2f}")
out["staffing_vs_lambda"]=scale

# 3. production-scale sensitivity
print("\n-- production sensitivity (lam=1.8, rho<=0.85) --")
sens={"baseline":dict(f=r["f"],c=r["c"],ES=r["ES"],rho=r["rho"])}
def srun(label,**kw): 
    rr=solve_vec(X,LAM_PROD,rho_max=0.85,**kw)
    sens[label]=dict(f=rr["f"],c=rr["c"],ES=rr["ES"],rho=rr["rho"]); 
    print(f"  {label:14s} f*={rr['f']:5.2f} c*={rr['c']:3d} rho={rr['rho']:.3f}")
srun("k_-50%",k=K*0.5); srun("k_+50%",k=K*1.5)
srun("verif_-25%",vvec=v0*0.75); srun("verif_+25%",vvec=v0*1.25)
srun("c_H_-50%",c_H=cH*0.5); srun("c_H_+50%",c_H=cH*1.5)
srun("w_e_-50%",w_e=we*0.5); srun("w_e_+50%",w_e=we*1.5)
out["production_sensitivity"]=sens

# 4. small vs production
small=json.load(open(_rj("exp_A_servicelevel.json")))["rho_cap_0.85"]
out["small_vs_production"]={
  "small_lam0.3":dict(f=small["f"],c=small["c"],ES=small["ES"],rho=small["rho"]),
  "production_lam1.8":dict(f=r["f"],c=r["c"],ES=r["ES"],rho=r["rho"])}
print(f"\nsmall  (0.3): f*={small['f']} c*={small['c']} rho={small['rho']}")
print(f"prod  (1.8): f*={r['f']} c*={r['c']} rho={r['rho']}")

json.dump(out,open(_rj("exp_G_production.json"),"w"),indent=2)
print("\nSaved.")
