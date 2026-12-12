"""Rebuttal figures R1..R4. -I safe."""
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
sys.path.insert(0,_HERE)
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import model_core as M
from exp_A_servicelevel import wq_mgc, min_c_servicelevel, CS2, solve_SL
plt.rcParams.update({"savefig.dpi":300,"font.size":10,"axes.edgecolor":"0.2",
                     "axes.linewidth":0.8,"grid.color":"0.85","figure.autolayout":True})
OUT=_FIG
import os; os.makedirs(OUT,exist_ok=True)
tau,v,e,cap,TIDS=M.tau,M.v,M.e,M.cap,M.TIDS; LAM,K=M.LAM,M.K

# ---- R1: utilisation & waiting vs friction, published staircase vs service-level ----
X=M.build_X(); FS=np.round(np.arange(0,12.0001,0.1),2)
# published staircase: c=floor(lam*ES)+1 at the cost-opt x for each f
rho_pub=[]; rho_sl=[]; wq_pub=[]; wq_sl=[]
for f in FS:
    H=((1-X)*tau).sum(1); V=(X*v).sum(1); Pn=(e*X**2).sum(1); ES=H+V*(1+K*f)
    # published
    cpub=np.floor(LAM*ES)+1; Zp=0.4*cpub+0.25*ES+5.0*Pn/(1+f); jp=int(Zp.argmin())
    rp=LAM*ES[jp]/cpub[jp]; rho_pub.append(rp)
    wq_pub.append(min(wq_mgc(LAM,ES[jp],int(cpub[jp]),CS2),200))
    # service level
    r=solve_SL.__wrapped__ if hasattr(solve_SL,"__wrapped__") else None
    csl=np.array([min_c_servicelevel(LAM,es,0.85,None,CS2) for es in ES])
    Zs=0.4*csl+0.25*ES+5.0*Pn/(1+f); js=int(Zs.argmin())
    rs=LAM*ES[js]/csl[js]; rho_sl.append(rs); wq_sl.append(wq_mgc(LAM,ES[js],int(csl[js]),CS2))
fig,ax=plt.subplots(1,2,figsize=(9,3.6))
ax[0].plot(FS,rho_pub,color="0.15",lw=1.6,label="Published staircase $\\lfloor\\lambda E[S]\\rfloor+1$")
ax[0].plot(FS,rho_sl,color="0.55",lw=1.6,ls="--",label="Service-level ($\\rho\\leq0.85$)")
ax[0].axhline(1.0,color="0.7",lw=0.8,ls=":"); ax[0].axhline(0.85,color="0.7",lw=0.8,ls=":")
ax[0].set_xlabel("Friction $f$"); ax[0].set_ylabel("Utilisation $\\rho$ at cost optimum")
ax[0].set_ylim(0.5,1.03); ax[0].legend(fontsize=8,frameon=True,edgecolor="0.5")
ax[1].semilogy(FS,wq_pub,color="0.15",lw=1.6,label="Published staircase")
ax[1].semilogy(FS,wq_sl,color="0.55",lw=1.6,ls="--",label="Service-level")
ax[1].set_xlabel("Friction $f$"); ax[1].set_ylabel("Mean wait $W_q$ (h, log)")
ax[1].legend(fontsize=8,frameon=True,edgecolor="0.5")
fig.savefig(f"{OUT}/R1_utilisation_waiting.pdf"); fig.savefig(f"{OUT}/R1_utilisation_waiting.png"); plt.close(fig)
print("R1 figure saved")

# ---- R2: stage-level bottleneck migration ----
B=json.load(open(_rj("exp_B_stages.json")))
stages=["S1","S2","S3","S4","S5","S6","S7","S8"]
scen=list(B.keys())
fig,ax=plt.subplots(figsize=(7.2,3.8)); w=0.26
greys=["0.75","0.5","0.2"]
for i,sc in enumerate(scen):
    rows={r["stage"]:r["rho"] for r in B[sc]["table"]}
    ax.bar(np.arange(8)+(i-1)*w,[rows[s] for s in stages],width=w,color=greys[i],
           edgecolor="black",lw=0.5,label=sc)
ax.set_xticks(range(8)); ax.set_xticklabels(stages)
ax.axvspan(5-0.5,5+0.5,color="0.9",zorder=0)
ax.annotate("Human review\n(Stage 6)",(5,ax.get_ylim()[1]*0.9),ha="center",fontsize=8)
ax.set_ylabel("Stage utilisation $\\rho$"); ax.set_xlabel("Pipeline stage")
ax.legend(fontsize=7.5,frameon=True,edgecolor="0.5",loc="upper left")
fig.savefig(f"{OUT}/R2_bottleneck_migration.pdf"); fig.savefig(f"{OUT}/R2_bottleneck_migration.png"); plt.close(fig)
print("R2 figure saved")

# ---- R3: optimal policy in simulation (sim vs analytic with CI) ----
C=json.load(open(_rj("exp_C_sim.json")))
pol=C["policies"]; names=[p["policy"] for p in pol]
xa=np.arange(len(pol))
fig,ax=plt.subplots(figsize=(6.4,3.8))
ax.errorbar(xa,[p["wq_sim"] for p in pol],yerr=[p["ci_half"] for p in pol],fmt="s",
            color="0.15",capsize=4,markerfacecolor="white",label="Simulation (40 reps, 95% CI)")
ax.plot(xa,[p["wq_analytic"] for p in pol],"o",color="0.55",label="M/G/c analytic (Allen–Cunneen)")
ax.set_xticks(xa); ax.set_xticklabels([n.replace("_","\n") for n in names],fontsize=8)
ax.set_ylabel("Mean wait $W_q$ (h)"); ax.legend(fontsize=8,frameon=True,edgecolor="0.5")
ax.set_title("Optimised policy evaluated in the DES",fontsize=10)
fig.savefig(f"{OUT}/R3_policy_in_sim.pdf"); fig.savefig(f"{OUT}/R3_policy_in_sim.png"); plt.close(fig)
print("R3 figure saved")

# ---- R4: error-reduction function sensitivity ----
D=json.load(open(_rj("exp_D_errorfuncs.json")))
ff=np.linspace(0,12,200)
forms={"$1/(1+f)$":lambda f:1/(1+f),"$e^{-f}$":lambda f:np.exp(-f),
       "$(1+f)^{-1/2}$":lambda f:(1+f)**-0.5,"$(1+f)^{-2}$":lambda f:(1+f)**-2}
fig,ax=plt.subplots(1,2,figsize=(9,3.6))
for lab,fn in forms.items(): ax[0].plot(ff,fn(ff),lw=1.5,label=lab)
ax[0].set_xlabel("Friction $f$"); ax[0].set_ylabel("Residual error factor $r(f)$")
ax[0].legend(fontsize=8,frameon=True,edgecolor="0.5")
labs=list(D.keys()); fstars=[D[k]["f"] for k in labs]
ax[1].barh(range(len(labs)),fstars,color="0.5",edgecolor="black",lw=0.5)
ax[1].set_yticks(range(len(labs))); ax[1].set_yticklabels([l.split(" [")[0] for l in labs],fontsize=8)
ax[1].set_xlabel("Optimal friction $f^*$")
fig.savefig(f"{OUT}/R4_error_function_sensitivity.pdf"); fig.savefig(f"{OUT}/R4_error_function_sensitivity.png"); plt.close(fig)
print("R4 figure saved")
print("All figures in",OUT)
