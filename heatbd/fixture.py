"""Invented daily climate-like values; no observed BMD/CanESM2 values."""
import numpy as np
import pandas as pd
from .data import ZONES,SCENARIOS,calendar_days

def synthetic(seed=42,hist_years=(1985,1992),future_years=(2041,2044),calendar="gregorian"):
    r=np.random.default_rng(seed)
    # Artificial coordinates and station IDs, not real meteorological stations.
    meta=pd.DataFrame({"station_id":[f"DEMO{i+1}" for i in range(7)],"zone":ZONES,
                       "latitude":[24.8,24.4,24.0,22.9,23.5,25.0,22.3],
                       "longitude":[89.2,89.1,88.8,89.4,90.3,91.1,91.8]})
    hist=[]; future=[]
    dates=calendar_days(*hist_years,calendar)
    fdates=calendar_days(*future_years,calendar)
    def pred(dates,shift=0.):
        n=len(dates); season=np.sin(2*np.pi*(dates.dayofyear.to_numpy()-90)/365)
        wet=np.cos(2*np.pi*(dates.dayofyear.to_numpy()-190)/365)
        warming=.015*(dates.year.to_numpy()-dates.year.min())
        return np.column_stack([season+shift+warming+r.normal(0,.12,n),
            wet+.10*shift+r.normal(0,.14,n),r.normal(0,1,n),r.normal(0,1,n),
            r.normal(0,1,n),r.normal(0,1,n)])
    names=[f"p_demo_{i+1}" for i in range(6)]
    for i,sid in enumerate(meta.station_id):
        x=pred(dates); t=27+4*x[:,0]+.2*x[:,2]+.15*i+r.normal(0,.6,len(x))
        h=np.clip(75+9*x[:,1]+.4*x[:,3]+.5*i+r.normal(0,1.7,len(x)),0,100)
        a=pd.DataFrame(x,columns=names).assign(station_id=sid,date=dates.strftime("%Y-%m-%d"),temp_c=t,rh_pct=h)
        hist.append(a)
        for sc,shift in zip(SCENARIOS,(.20,.38,.65)):
            z=pred(fdates,shift)
            future.append(pd.DataFrame(z,columns=names).assign(station_id=sid,
                          date=fdates.strftime("%Y-%m-%d"),scenario=sc))
    return pd.concat(hist,ignore_index=True),pd.concat(future,ignore_index=True),meta
