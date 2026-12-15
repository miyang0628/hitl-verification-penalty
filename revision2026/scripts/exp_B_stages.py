"""
Experiment B (R1-4, R2-1): stage-level bottleneck evidence.
Build an 8-stage pipeline with per-stage capacity, compute utilisation/bottleneck
location PRE-AI, POST-AI (no friction), and POST-AI+FRICTION(f*). Show the bottleneck
MIGRATES to Stage 6 (human review) and is FIXED there by friction. -I safe.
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

import sys, json
sys.path.insert(0, _HERE)
import numpy as np, pandas as pd
import model_core as M

# 8-stage pipeline (from paper Section 3 / queue_params.json: Stage 6 = HITL review).
# Per-stage work content (hours/case). Stages 1-5 are machine/fast stages; stage 6 is the
# human review-and-correction stage carrying the T1..T7 task bundle; 7-8 downstream.
# Machine stages: pre-AI vs post-AI reflect automation compressing non-review work.
LAM = M.LAM  # cases/hour arrival

# Per-stage server counts (resources). Machine stages have ample parallel capacity;
# the human review stage has c reviewers.
stage_servers_pre  = dict(S1=3,S2=3,S3=3,S4=3,S5=3,S6=12,S7=2,S8=2)

# Stage work content (hours per case). Stage 6 is assembled from the task bundle.
# Pre-AI: review stage 6 handles full human task times (tau summed over review tasks).
tau, v = M.tau, M.v
# Review-stage tasks are the 7 tasks; pre-AI review load = sum(tau) across tasks.
S6_pre = float(tau.sum())

def S6_load(x, f, k=M.K):
    """Review-stage per-case work content under delegation x and friction f."""
    H = ((1 - x) * tau).sum()
    V = (x * v).sum() * (1 + k*f)
    return float(H + V)

# Other stages: representative work content (hours/case). Pre-AI the upstream data/draft
# stages are heavy; post-AI they compress sharply (machine work near-instant).
stage_work_pre  = dict(S1=2.5, S2=3.0, S3=1.2, S4=1.0, S5=2.0, S6=S6_pre, S7=0.4, S8=0.3)
# Post-AI compression factors for machine stages (LLM drafting/scoring compress 60-97%).
compress = dict(S1=0.08, S2=0.033, S3=0.3, S4=0.4, S5=0.15, S7=1.0, S8=1.0)

def pipeline_table(x, f, label):
    rows=[]
    for s in ["S1","S2","S3","S4","S5","S6","S7","S8"]:
        if s=="S6":
            w = S6_load(x,f)
        elif label=="pre":
            w = stage_work_pre[s]
        else:
            w = stage_work_pre[s]*compress[s]
        c = stage_servers_pre[s]
        rho = LAM*w/c                 # utilisation at this stage
        rows.append(dict(stage=s, work_h=round(w,3), servers=c, rho=round(rho,4)))
    tb = pd.DataFrame(rows)
    tb["bottleneck"] = tb["rho"]==tb["rho"].max()
    return tb

# Delegation vectors
x_none = np.zeros(len(tau))                        # pre-AI: nothing delegated
# post-AI optimal delegation from service-level experiment (rho cap 0.85)
A = json.load(open(_rj("exp_A_servicelevel.json")))
x_star = np.array([A["rho_cap_0.85"]["x"][t] for t in M.TIDS])
f_star = A["rho_cap_0.85"]["f"]

scenarios = {
  "PRE-AI (no delegation, f=0)":      (x_none, 0.0, "pre"),
  "POST-AI (full delegation, f=0)":   (np.minimum(np.ones(len(tau)), M.cap), 0.0, "post"),
  "POST-AI + friction f* (optimal x)":(x_star, f_star, "post"),
}

out={}
for name,(x,f,lab) in scenarios.items():
    tb = pipeline_table(x,f,lab)
    bn = tb.loc[tb["bottleneck"].idxmax(),"stage"]
    out[name]=dict(bottleneck_stage=bn, max_rho=float(tb["rho"].max()),
                   S6_rho=float(tb.loc[tb.stage=="S6","rho"].iloc[0]),
                   table=tb.to_dict("records"))
    print(f"\n=== {name} ===  bottleneck = {bn}  (max rho={tb['rho'].max():.3f})")
    print(tb.to_string(index=False))

json.dump(out, open(_rj("exp_B_stages.json"),"w"), indent=2)
print("\nSaved exp_B_stages.json")

# --- Robustness: bottleneck location is about RELATIVE stage load, invariant to c scale ---
print("\n\n=== Bottleneck-GAP (S6 rho / next-busiest stage rho), robust to reviewer count ===")
import numpy as np
for lab,(x,f) in {"pre":(x_none,0.0),"post_f0":(np.minimum(np.ones(len(tau)),M.cap),0.0),
                  "post_fstar":(x_star,f_star)}.items():
    # work content per stage (independent of server count)
    works={}
    for s in ["S1","S2","S3","S4","S5","S6","S7","S8"]:
        if s=="S6": works[s]=S6_load(x,f)
        elif lab=="pre": works[s]=stage_work_pre[s]
        else: works[s]=stage_work_pre[s]*compress[s]
    s6=works["S6"]; others=max(w for k,w in works.items() if k!="S6")
    print(f"{lab:12s}: S6 work={s6:6.3f}h  next-heaviest non-review={others:6.3f}h  ratio={s6/others:5.2f}x")
