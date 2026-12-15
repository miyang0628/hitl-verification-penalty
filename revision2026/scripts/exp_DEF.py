"""Exp D/E/F rewritten with vectorised staffing. -I safe."""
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
sys.path.insert(0,_HERE)
import numpy as np, pandas as pd
import model_core as M
from exp_A_servicelevel import CS2

tau,v,e,cap,TIDS = M.tau,M.v,M.e,M.cap,M.TIDS
LAM,K = M.LAM,M.K
cH,wh,we = 0.4,0.25,5.0

def erlang_c_wq(lam,mu,c):
    a=lam/mu; rho=a/c
    if rho>=1: return float("inf")
    s=sum(a**n/math.factorial(n) for n in range(int(c))); last=a**c/(math.factorial(int(c))*(1-rho))
    return (last/(s+last))/(c*mu-lam)

def min_c_vec(ES, lam=LAM, rho_max=0.85, c_hi=80):
    """Vectorised: smallest int c with lam*ES/c < rho_max, i.e. c > lam*ES/rho_max."""
    return np.clip(np.floor(lam*ES/rho_max)+1, 1, c_hi).astype(int)

def solve_vec(X, red=lambda f:1.0/(1.0+f), rho_max=0.85, lam=LAM):
    FS=np.round(np.arange(0,12.0001,0.05),2)
    H=((1-X)*tau).sum(1); V=(X*v).sum(1); Pn=(e*X**2).sum(1)
    best=None
    for f in FS:
        ES=H+V*(1+K*f)
        c=min_c_vec(ES,lam,rho_max)
        Z=cH*c+wh*ES+we*Pn*red(f)
        j=int(Z.argmin())
        if best is None or Z[j]<best[0]:
            best=(float(Z[j]),float(f),int(c[j]),float(ES[j]),X[j].copy())
    return best

X=M.build_X()

# ---------- Exp D ----------
red_funcs={
 "hyperbolic 1/(1+f) [published]":lambda f:1.0/(1.0+f),
 "exponential e^{-f}":lambda f:math.exp(-f),
 "power (1+f)^{-0.5}":lambda f:(1.0+f)**-0.5,
 "power (1+f)^{-2}":lambda f:(1.0+f)**-2,
}
expD={}
for name,rf in red_funcs.items():
    z,f,c,es,x=solve_vec(X,red=rf)
    expD[name]=dict(f=round(f,2),c=c,ES=round(es,3),rho=round(LAM*es/c,4),cost=round(z,4))
    print(f"D| {name:32s} f*={f:5.2f} c*={c} ES={es:6.3f} rho={LAM*es/c:.3f} Z={z:.4f}")
json.dump(expD,open(_rj("exp_D_errorfuncs.json"),"w"),indent=2)

# ---------- Exp E ----------
def measures(x,f,label,rho_max=0.85):
    H=((1-x)*tau).sum(); V=(x*v).sum()*(1+K*f); ES=float(H+V)
    err=float((e*x**2).sum()); red=1.0/(1.0+f)
    c=int(min_c_vec(np.array([ES]),LAM,rho_max)[0]); rho=LAM*ES/c
    wq=erlang_c_wq(LAM,1.0/ES,c)*(1+CS2)/2.0
    Z=cH*c+wh*ES+we*err*red
    return dict(policy=label,ES=round(ES,3),c=c,rho=round(rho,4),Wq=round(wq,3),
                err_exposure=round(err*red,4),total_cost=round(Z,4))
A=json.load(open(_rj("exp_A_servicelevel.json")))
x_star=np.array([A["rho_cap_0.85"]["x"][t] for t in TIDS]); f_star=A["rho_cap_0.85"]["f"]
policies=[
 measures(np.zeros(len(tau)),0.0,"Human-only (no AI)"),
 measures(np.minimum(np.ones(len(tau)),cap),0.0,"Existing AI-assisted (full deleg, f=0)"),
 measures(np.minimum(np.ones(len(tau)),cap),f_star,"Fixed full delegation + friction f*"),
 measures(x_star,0.0,"Optimal delegation, no friction"),
 measures(x_star,f_star,"Proposed (optimal x*, friction f*)"),
]
dfE=pd.DataFrame(policies)
print("\nE| Policy comparison (service-level staffed rho<=0.85):")
print(dfE.to_string(index=False))
json.dump(policies,open(_rj("exp_E_policy_compare.json"),"w"),indent=2)

# ---------- Exp F: finer grid (vectorised, capped memory) ----------
expF={}
for gname,levels in {"coarse 0.25":(0,.25,.5,.75,1.0),
                     "fine 0.125":tuple(np.round(np.arange(0,1.0001,0.125),3))}.items():
    Xg=np.array(list(itertools.product(*[[l for l in levels if l<=cap[i]] for i in range(len(TIDS))])))
    z,f,c,es,x=solve_vec(Xg)
    expF[gname]=dict(gridpts=int(Xg.shape[0]),f=round(f,2),c=c,ES=round(es,3),cost=round(z,4),
                     x=dict(zip(TIDS,[round(float(t),4) for t in x])))
    print(f"\nF| grid {gname:12s} ({Xg.shape[0]} pts): f*={f:.2f} c*={c} ES={es:.3f} Z={z:.4f}")
    print("     x*=",expF[gname]["x"])
x_cont=np.minimum(np.clip((tau-v)/(2*e),0,1),cap)
expF["continuous_closed_form"]=dict(x=dict(zip(TIDS,[round(float(t),4) for t in x_cont])))
print("\nF| continuous closed-form x*=",expF["continuous_closed_form"]["x"])
# production scale
z,f,c,es,x=solve_vec(X,lam=1.8)
expF["production_scale_lam1.8"]=dict(f=round(f,2),c=c,ES=round(es,3))
print(f"\nF| production scale (lam=1.8/h): f*={f:.2f} c*={c} ES={es:.3f}")
json.dump(expF,open(_rj("exp_F_grid_scale.json"),"w"),indent=2)
