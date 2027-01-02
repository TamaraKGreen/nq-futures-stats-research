"""Independent plain-Python re-implementation on random days vs playbook_orb_vwap.py; then uncertainty tables."""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from research.strategies import playbook_orb_vwap as P
from research.scripts.build_15y import load_15y
def work(key):
    sym=key[:2]; a,b=P.HOURS[key]; tick=P.TICK[sym]
    _,orb,vw,_,_=P.run(key); out=[]
    df=load_15y(sym).set_index("ts"); 
    f=df.between_time("18:00","16:59") 
    dd=f.groupby("sess"); D=pd.DataFrame({"r":dd.high.max()-dd.low.min(),"n":dd.size()})
    D=D[(D.index.dayofweek<5)&(D.n>=.5*D.n.median())]
    o=orb[orb.variant=="base"].set_index("sess"); v=vw[vw.variant=="1min"].set_index("sess")
    bysess=dict(tuple(df.between_time(f"{a//60:02d}:{a%60:02d}",f"{(b-1)//60:02d}:{(b-1)%60:02d}").groupby("sess")))
    days=np.random.default_rng(1).choice(o.index.to_numpy(),400,replace=False); bo=bv=0
    for s in days:
        s=pd.Timestamp(s); x=bysess[s]; atr=D.r[D.index<s].iloc[-14:].mean()
        t0=x.index[0]; first=x[x.index<t0+pd.Timedelta(minutes=5)]; rest=x[x.index>=t0+pd.Timedelta(minutes=5)]
        d=np.sign(first.close.iloc[-1]-first.open.iloc[0]); pnl=0; inpos=False
        trig=first.high.max()+tick if d>0 else first.low.min()-tick
        if d:
            for r in rest.itertuples():
                # mirror shorts into longs
                O,H,L,C=(r.open,r.high,r.low,r.close) if d>0 else (-r.open,-r.low,-r.high,-r.close)
                if not inpos:
                    if H<d*trig: continue
                    inpos=True; e=max(O,d*trig); st=e-.1*atr
                    if L<=st: pnl=st-e; break
                else:
                    if L<=st: pnl=min(O,st)-e; break
            else:
                if inpos: pnl=C-e
        bo+=abs(pnl-o.gross[s])>1e-6
        tp=(x.high+x.low+x.close)/3; vwap=(tp*x.volume).cumsum()/x.volume.cumsum()
        sig=np.sign((x.close-vwap).round(10)).replace(0,np.nan).ffill().fillna(0)
        pos=sig.shift(1).fillna(0); nxt=x.open.shift(-1); nxt.iloc[-1]=x.close.iloc[-1]
        bv+=abs((pos*(nxt-x.open)).sum()-v.gross[s])>1e-6
    msg=f"{key}: mismatches in 400 random days: ORB {bo}, VWAP {bv}\n"
    cost=tick+P.COMM/P.PV[sym]; rng=np.random.default_rng(2)
    for nm,d in(("ORB",o),("VWAP",v)):
        for lab,m in(("0x",0),("1x",1)):
            r=((d.gross-m*cost*d.sides)/d.px).to_numpy()
            n=len(r);B=10;k=n//B
            boot=[(lambda q:q.mean()/q.std()*252**.5)(r[(rng.integers(0,n-B,k)[:,None]+np.arange(B)).ravel()]) for _ in range(2000)]
            top=np.sort(r)[::-1]
            msg+=f"  {nm} {lab}: Sharpe 95% CI {np.percentile(boot,2.5):.2f}..{np.percentile(boot,97.5):.2f}; sum {100*r.sum():.0f}%, without best 20 days {100*(r.sum()-top[:20].sum()):.0f}%\n"
        rr=(d.gross-cost*d.sides)/d.px*100; rg=d.gross/d.px*100
        y=pd.DataFrame({"gross%":rg.groupby(rg.index.year).sum(),"net1x%":rr.groupby(rr.index.year).sum()}).round(1).T
        msg+=f"  {nm} by year\n{y.to_string()}\n"
    hold=(v.close/v.px-1); msg+=f"  corr of ORB net with open-to-close move {np.corrcoef(o.gross/o.px,hold)[0,1]:.2f}; long open-to-close Sharpe {hold.mean()/hold.std()*252**.5:.2f}; commission alone = {P.COMM/P.PV[sym]/cost:.2f}x\n"
    return msg
if __name__=="__main__":
    pd.set_option("display.width",250)
    with ProcessPoolExecutor(3) as ex: print(*ex.map(work,P.HOURS))
