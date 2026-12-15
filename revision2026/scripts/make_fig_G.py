import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_ROOT = _os.path.abspath(_os.path.join(_HERE, "..", ".."))
_DATA = _os.path.join(_ROOT, "data")
_RES  = _os.path.join(_HERE, "..", "results")
_FIG  = _os.path.join(_HERE, "..", "figures")
_os.makedirs(_RES, exist_ok=True); _os.makedirs(_FIG, exist_ok=True)
def _rj(n): return _os.path.join(_RES, n)
def _fj(n): return _os.path.join(_FIG, n)

import json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
plt.rcParams.update({"savefig.dpi":300,"font.size":10,"axes.edgecolor":"0.2",
                     "axes.linewidth":0.8,"grid.color":"0.85","figure.autolayout":True})
d=json.load(open(_rj("exp_G_production.json")))
OUT=_FIG

sc=d["staffing_vs_lambda"]
lams=[sc[k]["lam"] for k in sc]; cs=[sc[k]["c"] for k in sc]
fs=[sc[k]["f"] for k in sc]; wqs=[sc[k]["wq"] for k in sc]

fig,ax=plt.subplots(1,2,figsize=(9,3.6))
# left: staffing & friction vs lambda
ax0=ax[0]; ax0b=ax0.twinx()
l1=ax0.plot(lams,cs,"o-",color="0.15",lw=1.6,label="reviewers $c^{*}$")
l2=ax0b.plot(lams,fs,"s--",color="0.55",lw=1.5,label="friction $f^{*}$")
ax0.axvline(1.8,color="0.8",lw=0.8,ls=":"); ax0.annotate("observed\nload",(1.8,2),fontsize=8,ha="center")
ax0.set_xlabel("Arrival rate $\\lambda$ (cases/h)"); ax0.set_ylabel("Reviewers $c^{*}$")
ax0b.set_ylabel("Friction $f^{*}$")
ax0.set_title("Service-level optimum scales with load",fontsize=9.5)
lns=l1+l2; ax0.legend(lns,[l.get_label() for l in lns],fontsize=8,loc="upper left",frameon=True,edgecolor="0.5")

# right: production-scale sensitivity of f* (tornado-ish)
sens=d["production_sensitivity"]
order=["w_e_-50%","k_+50%","verif_+25%","c_H_+50%","baseline","verif_-25%","c_H_-50%","k_-50%","w_e_+50%"]
labs=[o for o in order if o in sens]
vals=[sens[o]["f"] for o in labs]; cc=[sens[o]["c"] for o in labs]
colors=["0.3" if o=="baseline" else "0.6" for o in labs]
ax[1].barh(range(len(labs)),vals,color=colors,edgecolor="black",lw=0.5)
for i,(vv,c) in enumerate(zip(vals,cc)): ax[1].text(vv+0.1,i,f"c={c}",va="center",fontsize=7.5)
ax[1].set_yticks(range(len(labs))); ax[1].set_yticklabels(labs,fontsize=8)
ax[1].set_xlabel("Optimal friction $f^{*}$ (production, $\\lambda=1.8$)")
ax[1].set_title("Production-scale sensitivity",fontsize=9.5); ax[1].set_xlim(0,10)
fig.savefig(f"{OUT}/R5_production_scale.pdf"); fig.savefig(f"{OUT}/R5_production_scale.png")
print("R5 saved")
