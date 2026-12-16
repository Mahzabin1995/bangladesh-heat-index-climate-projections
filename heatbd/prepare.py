"""Optional local one-column predictor adapter. Explicit calendar metadata required."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from .data import calendar_days,SCENARIOS,sha256

def convert(manifest_path):
    path=Path(manifest_path)
    spec=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(spec,list) or not spec: raise ValueError("Nonempty manifest array required")
    groups={}; hashes=[]
    for row in spec:
        sid=str(row["station_id"]); sc=row["scenario"]; name=row["predictor"]
        if not sid or sc not in ("historical",*SCENARIOS) or not name.startswith("p_"):
            raise ValueError("Invalid predictor descriptor")
        dates=calendar_days(int(row["start_year"]),int(row["end_year"]),row["calendar"])
        if not len(dates): raise ValueError("Empty dates")
        source=Path(row["file"])
        if not source.is_absolute(): source=path.parent/source
        # Numeric one-column plain-text file, no guessed dates or missing markers.
        vals=np.loadtxt(source,ndmin=2)
        if vals.shape!=(len(dates),1) or not np.isfinite(vals).all() or (np.abs(vals)>1e10).any():
            raise ValueError(f"Length, column or missing sentinel mismatch: {source.name}")
        key=(sid,sc)
        if key not in groups:
            groups[key]=pd.DataFrame({"station_id":sid,"scenario":sc,"date":dates.strftime("%Y-%m-%d")})
        frame=groups[key]
        if name in frame or not np.array_equal(frame.date,dates.strftime("%Y-%m-%d")):
            raise ValueError("Duplicate predictor or mismatched group calendar")
        frame[name]=vals[:,0]
        hashes.append(dict(station_id=sid,scenario=sc,predictor=name,sha256=sha256(source),
                          start_year=row["start_year"],end_year=row["end_year"],calendar=row["calendar"]))
    columns=[set(g)-{"station_id","scenario","date"} for g in groups.values()]
    if any(c!=columns[0] for c in columns): raise ValueError("Different predictor groups")
    return pd.concat(groups.values(),ignore_index=True),hashes

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest",required=True,type=Path); p.add_argument("--output",required=True,type=Path)
    a=p.parse_args(argv); frame,hashes=convert(a.manifest)
    a.output.mkdir(parents=True,exist_ok=False)
    frame.to_csv(a.output/"predictors_local.csv",index=False)
    (a.output/"conversion_manifest.json").write_text(json.dumps(hashes,indent=2)+"\n")
if __name__=="__main__": main()
