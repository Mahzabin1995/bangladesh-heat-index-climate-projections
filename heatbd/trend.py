"""Sen slope, original MK, Yue-Wang-style all-lag variance correction, OLS."""
from collections import Counter
import numpy as np
from scipy.stats import norm,linregress

def _z(s,var):
    if s==0: return 0.
    if var<=0: return None
    return float((s-np.sign(s))/np.sqrt(var))

def mk(years,values):
    x=np.asarray(years,float); y=np.asarray(values,float)
    if x.ndim!=1 or x.shape!=y.shape or len(x)<5 or not np.isfinite(x).all() or not np.isfinite(y).all() or (np.diff(x)<=0).any():
        raise ValueError("Require >=5 unique increasing years with finite values")
    n=len(y); i,j=np.triu_indices(n,1); dy=y[j]-y[i]
    s=int(np.sign(dy).sum())
    ties=Counter(y)
    var=(n*(n-1)*(2*n+5)-sum(t*(t-1)*(2*t+5) for t in ties.values()))/18
    slope=float(np.median(dy/(x[j]-x[i])))
    z=_z(s,var); p=float(2*norm.sf(abs(z))) if z is not None else None
    reg=linregress(x,y)
    factor=None; corrected=None; cp=None; status="ok"
    if not np.allclose(np.diff(x),1):
        status="gapped_years_no_mmk"
    else:
        residual=y-slope*(x-x[0]); residual-=residual.mean()
        denom=float(residual@residual)
        if denom<=1e-18:
            factor=1.; status="zero_residual_variance_no_correction"
        else:
            acf=[float(residual[k:]@residual[:-k]/denom) for k in range(1,n)]
            factor=1+2*sum((1-k/n)*r for k,r in enumerate(acf,1))
        if factor<=1e-8:
            status="nonpositive_or_tiny_variance_correction"
        else:
            corrected=_z(s,var*factor)
            cp=float(2*norm.sf(abs(corrected))) if corrected is not None else None
    return dict(n=n,first_year=int(x[0]),last_year=int(x[-1]),mk_s=s,mk_variance=var,
            mk_z=z,mk_p=p,tau_a=float(s/(n*(n-1)/2)),
            mmk_factor=factor,mmk_z=corrected,mmk_p=cp,mmk_status=status,
            sen_f_per_year=slope,sen_f_per_decade=10*slope,
            ols_f_per_year=float(reg.slope),ols_f_per_decade=float(reg.slope*10),
            ols_r=float(reg.rvalue) if np.isfinite(reg.rvalue) else None,
            ols_p=float(reg.pvalue) if np.isfinite(reg.pvalue) else None)

def bh(pvalues):
    """Benjamini-Hochberg q-values; missing values remain NaN."""
    p=np.asarray(pvalues,dtype=float)
    good=np.isfinite(p)
    if ((p[good]<0)|(p[good]>1)).any(): raise ValueError("Invalid p")
    out=np.full(p.shape,np.nan); idx=np.flatnonzero(good)
    order=idx[np.argsort(p[idx])]
    if len(order):
        adjusted=p[order]*len(order)/np.arange(1,len(order)+1)
        out[order]=np.minimum(1,np.minimum.accumulate(adjusted[::-1])[::-1])
    return out
