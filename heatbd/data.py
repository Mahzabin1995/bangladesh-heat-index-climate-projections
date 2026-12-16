"""Validated local CSV schema, explicit calendar and coverage; no silent interpolation."""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd

SCENARIOS=("rcp26","rcp45","rcp85")
ZONES=("northern","northwestern","western","southwestern","southcentral","northeastern","southeastern")

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def calendar_days(start,end,calendar="gregorian"):
    dates=pd.date_range(f"{start}-01-01",f"{end}-12-31",freq="D")
    if calendar=="noleap": dates=dates[~((dates.month==2)&(dates.day==29))]
    elif calendar!="gregorian": raise ValueError("Use gregorian or noleap, not an inferred model calendar")
    return dates

def _need(df,columns):
    if df.columns.duplicated().any(): raise ValueError("Duplicate column names")
    if set(columns)-set(df.columns): raise ValueError(f"Missing columns: {sorted(set(columns)-set(df.columns))}")

def stations(df):
    _need(df,["station_id","zone","latitude","longitude"])
    f=df[["station_id","zone","latitude","longitude"]].copy()
    if f.station_id.isna().any() or f.zone.isna().any(): raise ValueError("Missing station ID/zone")
    f.station_id=f.station_id.astype(str).str.strip()
    f.zone=f.zone.astype(str).str.strip().str.lower()
    if f.station_id.eq("").any() or f.station_id.duplicated().any() or not f.zone.isin(ZONES).all():
        raise ValueError("Station IDs must be unique, zones must use named dictionary")
    for c in ("latitude","longitude"): f[c]=pd.to_numeric(f[c],errors="raise")
    if not np.isfinite(f[["latitude","longitude"]]).all().all(): raise ValueError("Missing geo coordinates")
    if not (f.latitude.between(-90,90)&f.longitude.between(-180,180)).all():
        raise ValueError("Invalid WGS84 latitude/longitude")
    return f

def predictor_names(df):
    cols=sorted(c for c in df if c.startswith("p_"))
    if not cols: raise ValueError("At least one matched large-scale predictor column p_* required")
    return cols

def validate_daily(df,meta,features,kind,start,end,calendar="gregorian",min_coverage=.95):
    if not 0<min_coverage<=1: raise ValueError("Invalid coverage")
    base=["station_id","date",*features]
    extra=["temp_c","rh_pct"] if kind=="historical" else ["scenario"] if kind=="future" else None
    if extra is None: raise ValueError("Unknown daily input kind")
    _need(df,[*base,*extra])
    if set(predictor_names(df))!=set(features): raise ValueError("Predictor columns differ")
    f=df[[*base,*extra]].copy()
    if f.station_id.isna().any(): raise ValueError("Missing station ID")
    f.station_id=f.station_id.astype(str).str.strip()
    # Exact ISO date labels; no ambiguous timestamps.
    raw=f.date.astype(str)
    if not raw.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all(): raise ValueError("Use ISO dates YYYY-MM-DD")
    f.date=pd.to_datetime(raw,format="%Y-%m-%d",errors="raise")
    expected=calendar_days(start,end,calendar)
    if not f.date.isin(expected).all(): raise ValueError("Date outside requested period/calendar")
    if set(f.station_id)!=set(meta.station_id): raise ValueError("Input station set does not match metadata")
    cols=["station_id","date"]
    if kind=="future":
        f.scenario=f.scenario.astype(str).str.lower()
        if set(f.scenario)!=set(SCENARIOS): raise ValueError("Require all three scenario labels")
        cols=["scenario",*cols]
    if f.duplicated(cols).any(): raise ValueError("Duplicate station/date(/scenario)")
    for c in features: f[c]=pd.to_numeric(f[c],errors="raise")
    if not np.isfinite(f[features]).all().all(): raise ValueError("Missing/nonfinite predictors; resolve offline")
    audit=[]
    if kind=="historical":
        for c in ("temp_c","rh_pct"):
            f[c]=pd.to_numeric(f[c],errors="raise")
            if np.isinf(f[c]).any(): raise ValueError("Infinite observation")
        if not f.temp_c.dropna().between(-90,65).all() or not f.rh_pct.dropna().between(0,100).all():
            raise ValueError("Check temperature Celsius and RH percent")
        for sid,g in f.groupby("station_id"):
            n=int(g[["temp_c","rh_pct"]].notna().all(axis=1).sum())
            coverage=n/len(expected)
            if coverage<min_coverage: raise ValueError(f"Insufficient paired daily coverage: {sid}")
            audit.append(dict(station_id=sid,scenario="historical",expected_days=len(expected),
                input_days=len(g),valid_paired_days=n,coverage=coverage))
    else:
        for sc in SCENARIOS:
            for sid in meta.station_id:
                g=f[(f.scenario==sc)&(f.station_id==sid)]
                if len(g)!=len(expected): raise ValueError(f"Incomplete future days: {sc}/{sid}")
                audit.append(dict(station_id=sid,scenario=sc,expected_days=len(expected),
                    input_days=len(g),valid_paired_days=len(g),coverage=1.))
    return f.sort_values(cols).reset_index(drop=True),pd.DataFrame(audit)

def load(hist_path,future_path,stations_path):
    return (pd.read_csv(hist_path,dtype={"station_id":str,"date":str}),
            pd.read_csv(future_path,dtype={"station_id":str,"date":str}),
            stations(pd.read_csv(stations_path,dtype={"station_id":str})))
