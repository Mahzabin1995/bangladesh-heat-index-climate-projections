"""Deterministic MLR analogue to SDSM, with train-only screening and honest validation."""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from .heat import heat_index

@dataclass(frozen=True)
class Linear:
    features:tuple[str,...]
    mean:np.ndarray
    scale:np.ndarray
    coeff:np.ndarray
    def predict(self,df):
        x=(df.loc[:,list(self.features)].to_numpy(float)-self.mean)/self.scale
        return self.coeff[0]+x@self.coeff[1:]

def screen(train,target,features,max_features):
    """Absolute Pearson r on calibration only, stable ties; exclude constant variables."""
    y=train[target].to_numpy(float); scores=[]
    if np.std(y)<=1e-12: raise ValueError("Constant calibration target")
    if max_features<1: raise ValueError("max_features must be positive")
    for c in features:
        x=train[c].to_numpy(float)
        if np.std(x)>1e-12: scores.append((c,float(np.corrcoef(x,y)[0,1])))
    scores.sort(key=lambda a:(-abs(a[1]),a[0]))
    if not scores: raise ValueError("All calibration predictors constant")
    return scores[:max_features]

def fit(df,target,features):
    x=df.loc[:,features].to_numpy(float); y=df[target].to_numpy(float)
    mu=x.mean(0); sd=x.std(0)
    if (sd<=1e-12).any(): raise ValueError("Constant regression predictor")
    A=np.column_stack([np.ones(len(x)),(x-mu)/sd])
    if len(x)<=A.shape[1] or np.linalg.matrix_rank(A)<A.shape[1]:
        raise ValueError("Insufficient or collinear design; reduce feature count")
    coeff=np.linalg.lstsq(A,y,rcond=None)[0]
    return Linear(tuple(features),mu,sd,coeff)

def bounded(p,target):
    if not np.isfinite(p).all(): raise ValueError("Nonfinite model predictions")
    if target=="rh_pct": return np.clip(p,0,100),int(((p<0)|(p>100)).sum())
    if not ((p>=-90)&(p<=65)).all(): raise ValueError("Implausible extrapolated temperature")
    return p,0

def metrics(y,p):
    y=np.asarray(y,float); p=np.asarray(p,float)
    if y.shape!=p.shape or y.ndim!=1 or len(y)<2 or not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError("Invalid validation vectors")
    e=y-p; ss=np.sum(e*e); denom=np.sum((y-y.mean())**2)
    return dict(n=len(y),r2=float(1-ss/denom) if denom>0 else None,
        rmse=float(np.sqrt(np.mean(e**2))),mae=float(np.mean(np.abs(e))),
        bias=float(np.mean(p-y)),residual_sd=float(np.std(e,ddof=1)),
        durbin_watson=float(np.sum(np.diff(e)**2)/ss) if ss>0 else None)

def run_models(hist,future,features,max_features=5,method="paper"):
    reports=[]; models=[]; future_rows=[]; heldout=[]
    for sid,g in hist.groupby("station_id",sort=True):
        g=g.sort_values("date")
        # Chronological date cutoff based on all available day rows, never random.
        cut=int(.70*len(g))
        if cut<20 or len(g)-cut<10: raise ValueError("Too few historical dates")
        cutoff=g.iloc[cut].date
        train=g[g.date<cutoff]; valid=g[g.date>=cutoff]
        f=future[future.station_id==sid].copy()
        val=valid[["station_id","date","temp_c","rh_pct"]].copy()
        for target in ("temp_c","rh_pct"):
            tr=train.dropna(subset=[target]); va=valid.dropna(subset=[target])
            if len(tr)<20 or len(va)<10: raise ValueError(f"Insufficient calibration/validation: {sid}/{target}")
            ranked=screen(tr,target,features,max_features)
            selected=[c for c,_ in ranked]
            m=fit(tr,target,selected)
            vraw=m.predict(va); vp,nclip=bounded(vraw,target)
            reports.append(dict(station_id=sid,target=target,n_calibration=len(tr),
                calibration_start=str(tr.date.min().date()),calibration_end=str(tr.date.max().date()),
                validation_start=str(va.date.min().date()),validation_end=str(va.date.max().date()),
                selected=";".join(selected),validation_clipped=nclip,**metrics(va[target],vp)))
            val[target+"_pred"]=np.nan; val.loc[va.index,target+"_pred"]=vp
            # Lock the selected features before final refit on all historical available values.
            final=fit(g.dropna(subset=[target]),target,selected)
            fp,clips=bounded(final.predict(f),target)
            f[target]=fp
            models.append(dict(station_id=sid,target=target,features=selected,
                selection_r={c:v for c,v in ranked},calibration_mean=m.mean.tolist(),
                calibration_scale=m.scale.tolist(),calibration_coeff=m.coeff.tolist(),
                refit_mean=final.mean.tolist(),refit_scale=final.scale.tolist(),
                refit_coeff=final.coeff.tolist(),future_clipped=clips,n_refit=int(g[target].notna().sum())))
        paired=val.dropna(subset=["temp_c","rh_pct","temp_c_pred","rh_pct_pred"]).copy()
        if len(paired)<2: raise ValueError("No paired holdout data")
        paired["hi_observed_f"]=heat_index(paired.temp_c,paired.rh_pct,method)
        paired["hi_predicted_f"]=heat_index(paired.temp_c_pred,paired.rh_pct_pred,method)
        reports.append(dict(station_id=sid,target="hi_f_derived",n_calibration=None,
            validation_start=str(paired.date.min().date()),validation_end=str(paired.date.max().date()),
            **metrics(paired.hi_observed_f,paired.hi_predicted_f)))
        heldout.append(paired)
        future_rows.append(f[["scenario","station_id","date","temp_c","rh_pct"]])
    return pd.concat(future_rows,ignore_index=True),pd.DataFrame(reports),models,pd.concat(heldout,ignore_index=True)
