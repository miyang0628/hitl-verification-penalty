"""
Experiment C (R1-6, R2-3): evaluate the OPTIMISED POLICY in the DES.
The published sim used a fixed 4h scenario mixture, never the optimal policy.
Here we drive the M/G/c simulator with the service time implied by the optimal
(x*, c*, f*) policy and compare simulated Wq to the M/G/c analytic approximation,
with 40 replications and 95% CIs. -I safe. numpy only (hot loop vectorised per rep).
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

import sys, json, math
sys.path.insert(0, _HERE)
import numpy as np
import model_core as M

A = json.load(open(_rj("exp_A_servicelevel.json")))
qp = json.load(open(_dj("queue_params.json")))

LAM = M.LAM
# Service-time distribution for a reviewed case under the optimal policy:
# per-case review time has mean ES* (hours). We keep the firm's two-point shape
# (prime fast / scarce slow) but RESCALE it so its mean equals the policy-implied ES*,
# preserving the empirical CV. This is the "connection" the referees asked to see:
# delegation x*,f*  ->  ES*  ->  service-time dist  ->  queueing Wq.
p = qp["client_mix"]["prime_share"]
sf0, ss0 = qp["service_time_type_means"]["s_fast_prime_hours"], qp["service_time_type_means"]["s_slow_scarce_hours"]
ES0 = p*sf0 + (1-p)*ss0

def erlang_c_wq(lam, mu, c):
    a=lam/mu; rho=a/c
    if rho>=1: return float("inf")
    s=sum(a**n/math.factorial(n) for n in range(c)); last=a**c/(math.factorial(c)*(1-rho))
    return (last/(s+last))/(c*mu-lam)

def simulate_mgc(lam, sf, ss, p, c, n_jobs=20000, warmup=2000, seed=0):
    rng=np.random.default_rng(seed); free=np.zeros(c); t=0.0; waits=[]
    for i in range(n_jobs+warmup):
        t+=rng.exponential(1.0/lam)
        svc= sf if rng.random()<p else ss
        j=int(np.argmin(free)); start=max(t,free[j]); free[j]=start+svc
        if i>=warmup: waits.append(start-t)
    return float(np.mean(waits))

def ci(vals):
    m=float(np.mean(vals)); h=1.96*float(np.std(vals,ddof=1))/math.sqrt(len(vals)); return m,h

def eval_policy(name, ES_star, c_star, R=40):
    scale=ES_star/ES0
    sf, ss = sf0*scale, ss0*scale
    ES2 = p*sf**2+(1-p)*ss**2; cs2=(ES2-ES_star**2)/ES_star**2
    rho = LAM*ES_star/c_star
    # analytic M/G/c approx (Allen-Cunneen/KLB)
    wq_an = erlang_c_wq(LAM, 1.0/ES_star, c_star)*(1+cs2)/2.0
    sims=[simulate_mgc(LAM, sf, ss, p, c_star, seed=s) for s in range(R)]
    m,h=ci(sims)
    res=dict(policy=name, ES_star=round(ES_star,3), c=c_star, rho=round(rho,4),
             cs2=round(cs2,3), wq_analytic=round(wq_an,4), wq_sim=round(m,4),
             ci_half=round(h,4), in_ci=bool(m-h<=wq_an<=m+h),
             err_pct=round(100*(m-wq_an)/wq_an,3) if wq_an>0 else None, reps=R)
    print(json.dumps(res,indent=2)); return res

if __name__=="__main__":
    out=[]
    # The published optimum (rho=0.9987) is NOT simulable as a stable queue at c=2 -> show why
    pub=A["published_baseline"]
    rho_pub=LAM*pub["ES"]/pub["c"]
    print(f"Published optimum rho={rho_pub:.4f} at c={pub['c']} -> queue effectively unstable; Wq explodes. Not a deployable policy.\n")
    # Service-level policies ARE simulable:
    out.append(eval_policy("rho_cap_0.85", A["rho_cap_0.85"]["ES"], A["rho_cap_0.85"]["c"]))
    out.append(eval_policy("wq_cap_8h",    A["wq_cap_8h"]["ES"],    A["wq_cap_8h"]["c"]))
    out.append(eval_policy("wait_cost_obj",A["wait_cost_objective"]["ES"], A["wait_cost_objective"]["c"]))
    json.dump(dict(published_rho=round(rho_pub,4), policies=out),
              open(_rj("exp_C_sim.json"),"w"), indent=2)
