"""Offline workflow: local observations/predictors, synthetic smoke, no external requests."""
import argparse
import json
from pathlib import Path
import platform
import numpy as np
import pandas as pd
from .data import load,stations,predictor_names,validate_daily,sha256
from .fixture import synthetic
from .downscale import run_models
from .aggregate import daily_hi,seasonal,period_summary,trends
from .spatial import station_geojson,grid
from .plots import seasonal_plot,station_panels,zone_densities

def dump(path,obj):
    Path(path).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n",encoding="utf-8")

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument("--synthetic",action="store_true")
    source.add_argument("--historical",type=Path)
    p.add_argument("--future",type=Path); p.add_argument("--stations",type=Path)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--historical-years",nargs=2,type=int,default=None)
    p.add_argument("--future-years",nargs=2,type=int,default=None)
    p.add_argument("--historical-calendar",choices=["gregorian","noleap"],default="gregorian")
    p.add_argument("--future-calendar",choices=["gregorian","noleap"],default="gregorian")
    p.add_argument("--max-features",type=int,default=5)
    p.add_argument("--hi-method",choices=["paper","nws"],default="paper")
    p.add_argument("--min-coverage",type=float,default=.95)
    p.add_argument("--boundary",type=Path)
    p.add_argument("--grid-step",type=float,default=.1); p.add_argument("--max-km",type=float,default=100)
    a=p.parse_args(argv)
    hyears=a.historical_years or ([1985,1992] if a.synthetic else [1985,2015])
    fyears=a.future_years or ([2041,2044] if a.synthetic else [2041,2070])
    if hyears[0]>hyears[1] or fyears[0]>fyears[1] or hyears[1]>=fyears[0]:
        raise ValueError("Require non-overlapping ordered periods")
    if a.synthetic:
        if a.future or a.stations or a.boundary or a.historical_calendar!=a.future_calendar:
            raise ValueError("Synthetic mode has its own invented locations/calendar; no actual boundary")
        hist,future,meta=synthetic(a.seed,hyears,fyears,a.historical_calendar); meta=stations(meta)
        hashes={}; label="SYNTHETIC software demonstration (not Bangladesh climate results)"
    else:
        if not a.future or not a.stations: raise ValueError("Provide --future and --stations")
        hist,future,meta=load(a.historical,a.future,a.stations)
        hashes={k:sha256(v) for k,v in [("historical",a.historical),("future",a.future),("stations",a.stations)]}
        if a.boundary: hashes["boundary"]=sha256(a.boundary)
        label="LOCAL independent data run (not historical replication)"
    features=predictor_names(hist)
    hist,ha=validate_daily(hist,meta,features,"historical",*hyears,a.historical_calendar,a.min_coverage)
    future,fa=validate_daily(future,meta,features,"future",*fyears,a.future_calendar,1.)
    a.output.mkdir(parents=True,exist_ok=False); out=a.output
    dump(out/"manifest.json",dict(data_status=label,historical_years=hyears,future_years=fyears,
        historical_calendar=a.historical_calendar,future_calendar=a.future_calendar,station_count=len(meta),
        historical_rows=len(hist),future_rows=len(future),features=features,max_features=a.max_features,
        hi_method=a.hi_method,sha256=hashes,min_coverage=a.min_coverage,python=platform.python_version(),
        numpy=np.__version__,pandas=pd.__version__,seed=a.seed,
        note="Synthetic or independently supplied data; not original SDSM output"))
    pd.concat([ha,fa]).to_csv(out/"input_coverage.csv",index=False)
    projected,validation,model,heldout=run_models(hist,future,features,a.max_features,a.hi_method)
    validation.to_csv(out/"validation_metrics.csv",index=False)
    heldout.to_csv(out/"validation_local.csv",index=False)
    dump(out/"model_parameters.json",model)
    daily=daily_hi(hist,projected,meta,a.hi_method)
    daily.to_csv(out/"daily_hi_local.csv",index=False)
    seas=seasonal(daily,a.historical_calendar,a.future_calendar,a.min_coverage)
    seas.to_csv(out/"station_year_season.csv",index=False)
    period,zone=period_summary(seas,meta)
    period.to_csv(out/"station_period.csv",index=False); zone.to_csv(out/"zone_period.csv",index=False)
    trend_table=trends(seas)
    trend_table.to_csv(out/"historical_trends.csv",index=False)
    station_geojson(trend_table.merge(meta[["station_id","latitude","longitude"]],on="station_id",validate="many_to_one"),out/"trend_points.geojson")
    station_geojson(period,out/"station_points.geojson")
    seasonal_plot(zone,out/"seasonal_hi.png",label)
    station_panels(period,out/"station_hi.png",label)
    zone_densities(seas,out/"annual_density.png",label)
    if a.boundary:
        grid(period,a.boundary,a.grid_step,a.max_km).to_csv(out/"idw_grid_local.csv",index=False)
    dump(out/"complete.json",{"status":"completed","data_status":label,"idw_requested":bool(a.boundary)})
    print(f"Completed offline workflow: {out}")
if __name__=="__main__": main()
