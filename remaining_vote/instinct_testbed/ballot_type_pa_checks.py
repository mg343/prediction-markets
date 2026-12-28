# Step: Sensitivity and crossing times for ballot_type_pa.py. Status: current, in report.  Index: SCRIPTS.md
"""Checks for ballot_type_pa.py: all 48 captures to the AP call, sensitivity to the hand-set settings, the split at
9:40pm ET (about 20% of Election Day votes in), and first time each of model / Kalshi fell below 10% and 5% Harris.
Writes probe2/ballot_type_pa_allcaptures.csv.  Usage: .venv/bin/python ballot_type_pa_checks.py
"""
import os, sys, contextlib, io
import numpy as np, pandas as pd
from scipy.stats import norm
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import ballot_type_pa as BT, pa2024_core as PA, leadlag_panel as LL, conformal_fix as CF
with contextlib.redirect_stdout(io.StringIO()):
    state, call = PA.get_state_counts(); s20, T20, _ = PA.get_baselines(); kal = 1 - PA.get_kalshi()
mail = BT.mail_returned(); ct = BT.counts_by_type()
names = sorted(set(ct.county) & set(T20.index)); T20, s20 = T20.loc[names].astype(float), s20.loc[names]
def run():
    rows=[]
    for t,g in ct.groupby("t"):
        if t > call: continue
        ap = float(state.expected[state.t <= t].iloc[-1]) if (state.t <= t).any() else float(state.expected.iloc[0])
        r = BT.run_capture(g, mail, s20, T20, ap); r["t"]=t; rows.append(r)
    D = pd.DataFrame(rows); D = D[D.counted != 0].reset_index(drop=True)
    D["P"] = norm.cdf(D.M_bt/D.S_bt); D["K"] = [LL.at(kal, None, t+LL.LAG) for t in D.t]; return D
def leadlag(D, h):
    hz=pd.Timedelta(minutes=h); LM=LL.logit(D.P.to_numpy()); LK0=LL.logit(D.K.to_numpy())
    LK1=np.array([LL.logit(LL.at(kal,None,t+LL.LAG+hz)) for t in D.t])
    LM1=np.array([LM[D.t.searchsorted(t+hz)] if (D.t>=t+hz).any() else np.nan for t in D.t]); ok=~np.isnan(LM1); gap=LM-LK0
    return np.polyfit(gap,LK1-LK0,1)[0], np.polyfit(-gap[ok],(LM1-LM)[ok],1)[0]
won=0.0
def report(tag):
    D=run(); b=lambda P: np.mean((P-won)**2)
    win = lambda a,b_: D[(D.t.dt.tz_convert(PA.ET).dt.strftime("%H:%M")>=a)&(D.t.dt.tz_convert(PA.ET).dt.strftime("%H:%M")<b_)]
    ev = win("21:40","23:59"); 
    ll = {h: leadlag(D,h) for h in (15,30,60)}
    z = (CF.PA_FINAL-D.M_bt)/D.S_bt
    print(f"{tag:28s} n={len(D)} Brier bt {b(D.P):.3f} kalshi {b(D.K):.3f} | 9:40pm-midnight bt {b(ev.P):.3f} kalshi {b(ev.K):.3f} | cover90 {np.mean(np.abs(z)<1.645):.0%} | "
          + " ".join(f"h{h}: K->M {k:+.2f} M->K {m:+.2f}" for h,(k,m) in ll.items()))
    return D
D=report("baseline")
D[["t","P","K","M_bt","S_bt"]].to_csv("probe2/ballot_type_pa_allcaptures.csv", index=False)
for name,val in (("MIN_IN",0.10),("MIN_IN",0.50),("MAIL_SD",0.02),("MAIL_SD",0.08),("AP_SD",0.04),("TAU_FLOOR",0.05)):
    old=getattr(BT,name); setattr(BT,name,val); report(f"{name}={val}"); setattr(BT,name,old)
old=BT.PRIOR_SD.copy(); BT.PRIOR_SD=old*2; report("PRIOR_SD x2"); BT.PRIOR_SD=old*0.5; report("PRIOR_SD x0.5"); BT.PRIOR_SD=old
# first time each crosses below 10% / 5%
for col in ("P","K"):
    for th in (0.10,0.05):
        s=D[D[col]<th]; print(col, th, s.t.min().tz_convert(PA.ET).strftime("%H:%M") if len(s) else None)
print("--- split at 21:40 ET (about 20% of Election Day votes in)")
cut = pd.Timestamp("2024-11-06 02:40", tz="UTC")
for tag, sub in (("before 21:40", D[D.t < cut]), ("from 21:40", D[D.t >= cut])):
    sub = sub.reset_index(drop=True)
    # horizons look forward over the whole night, but regressions use only updates in the window
    hz_out=[]
    for h in (15,30,60):
        hz=pd.Timedelta(minutes=h); LM=LL.logit(D.P.to_numpy())
        idx=D.index[D.t.isin(sub.t)]
        LMs=LM[idx]; LK0=LL.logit(D.K.to_numpy()[idx]); LK1=np.array([LL.logit(LL.at(kal,None,t+LL.LAG+hz)) for t in sub.t])
        LM1=np.array([LM[D.t.searchsorted(t+hz)] if (D.t>=t+hz).any() else np.nan for t in sub.t]); ok=~np.isnan(LM1); gap=LMs-LK0
        hz_out.append(f"h{h}: K->M {np.polyfit(gap,LK1-LK0,1)[0]:+.2f} M->K {np.polyfit(-gap[ok],(LM1-LMs)[ok],1)[0]:+.2f}")
    print(f"{tag:14s} n={len(sub)} Brier bt {np.mean(sub.P**2):.3f} kalshi {np.mean(sub.K**2):.3f} mean P bt {sub.P.mean():.2f} kalshi {sub.K.mean():.2f} | "+" ".join(hz_out))
