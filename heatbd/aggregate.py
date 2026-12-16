"""Daily heat index -> station-year/season -> station period and zone summaries."""
import numpy as np
import pandas as pd
from .heat import heat_index,research_class,LABELS
from .data import calendar_days
from .trend import mk,bh

SEASONS={"annual":list(range(1,13)),"hot_summer":[3,4,5],"humid_summer":[6,7,8]}

def daily_hi(hist,future,meta,method):
    obs=hist.dropna(subset=["temp_c","rh_pct"])[["station_id","date","temp_c","rh_pct"]].copy()
    obs["scenario"]="historical"
    d=pd.concat([obs,future],ignore_index=True).merge(meta,on="station_id",how="left",validate="many_to_one")
    d["hi_f"]=heat_index(d.temp_c,d.rh_pct,method)
    d["hi_c"]=(d.hi_f-32)/1.8
    d["research_band"]=research_class(d.hi_f)
    d["year"]=d.date.dt.year
    return d

def seasonal(d,historical_calendar="gregorian",future_calendar="gregorian",min_coverage=.95):
    rows=[]
    for (sc,sid,zone,year),g in d.groupby(["scenario","station_id","zone","year"],sort=True):
        cal=historical_calendar if sc=="historical" else future_calendar
        expected=calendar_days(year,year,cal)
        for name,months in SEASONS.items():
            sub=g[g.date.dt.month.isin(months)]
            n=len(sub); exp=int(np.isin(expected.month,months).sum()); coverage=n/exp
            if coverage<min_coverage: continue
            row=dict(scenario=sc,station_id=sid,zone=zone,year=year,season=name,days=n,
                     expected_days=exp,coverage=coverage,mean_hi_f=float(sub.hi_f.mean()),
                     mean_temp_c=float(sub.temp_c.mean()),mean_rh_pct=float(sub.rh_pct.mean()))
            for band in LABELS: row["days_"+band]=int((sub.research_band==band).sum())
            rows.append(row)
    if not rows: raise ValueError("No station-year-season passed coverage")
    return pd.DataFrame(rows)

def period_summary(seas,meta):
    """Each valid station-year equal weight; no pooling that weights by day or zone population."""
    keys=["scenario","station_id","zone","season"]
    period=seas.groupby(keys,as_index=False).agg(mean_hi_f=("mean_hi_f","mean"),
        years=("year","nunique"),first_year=("year","min"),last_year=("year","max"),
        min_coverage=("coverage","min"),mean_temp_c=("mean_temp_c","mean"),
        mean_rh_pct=("mean_rh_pct","mean"))
    period["mean_hi_c"]=(period.mean_hi_f-32)/1.8
    period["mean_research_band"]=research_class(period.mean_hi_f)
    obs=period[period.scenario=="historical"][["station_id","season","mean_hi_f"]].rename(columns={"mean_hi_f":"baseline_hi_f"})
    period=period.merge(obs,on=["station_id","season"],how="left",validate="many_to_one")
    period["delta_hi_f"]=period.mean_hi_f-period.baseline_hi_f
    period["delta_hi_c"]=period.delta_hi_f/1.8
    period=period.merge(meta[["station_id","latitude","longitude"]],on="station_id",validate="many_to_one")
    zone=period.groupby(["scenario","zone","season"],as_index=False).agg(
        mean_hi_f=("mean_hi_f","mean"),mean_hi_c=("mean_hi_c","mean"),
        delta_hi_f=("delta_hi_f","mean"),stations=("station_id","nunique"),
        paired_stations=("delta_hi_f","count"),min_years=("years","min"))
    zone["delta_hi_c"]=zone.delta_hi_f/1.8
    return period,zone

def trends(seas):
    rows=[]
    for (sid,zone,name),g in seas[seas.scenario=="historical"].groupby(["station_id","zone","season"]):
        g=g.sort_values("year")
        if len(g)<5:
            rows.append(dict(station_id=sid,zone=zone,season=name,n=len(g),mmk_status="insufficient_years"))
        else:
            rows.append(dict(station_id=sid,zone=zone,season=name,**mk(g.year,g.mean_hi_f)))
    out=pd.DataFrame(rows)
    if "mmk_p" in out: out["mmk_bh_q"]=bh(out.mmk_p)
    return out
