"""Heat-index methods and research categories. Inputs C and RH percent."""
import numpy as np

LABELS=("below_caution","caution","extreme_caution","danger","extreme_danger")

def _inputs(temp_c,rh_pct):
    t,r=np.broadcast_arrays(np.asarray(temp_c,dtype=float),np.asarray(rh_pct,dtype=float))
    if not np.isfinite(t).all() or not np.isfinite(r).all():
        raise ValueError("Heat index requires finite temperature and humidity")
    if ((r<0)|(r>100)).any() or ((t< -90)|(t>65)).any():
        raise ValueError("RH must be 0–100 percent; temperature must be plausible Celsius")
    return t*1.8+32,r

def polynomial(t,r):
    """Rothfusz regression in Fahrenheit; corrected notation of paper Eq. 2."""
    return (-42.379+2.04901523*t+10.14333127*r-.22475541*t*r
            -.00683783*t*t-.05481717*r*r+.00122874*t*t*r
            +.00085282*t*r*r-.00000199*t*t*r*r)

def heat_index(temp_c,rh_pct,method="paper"):
    t,r=_inputs(temp_c,rh_pct)
    p=polynomial(t,r)
    if method=="paper":
        return p
    if method!="nws": raise ValueError("Method must be paper or nws")
    simple=.5*(t+61+1.2*(t-68)+.094*r)
    estimate=(simple+t)/2
    low=(r<13)&(t>=80)&(t<=112)
    hi=(r>85)&(t>=80)&(t<=87)
    p=p-np.where(low,(13-r)/4*np.sqrt(np.maximum(0,(17-np.abs(t-95))/17)),0)
    p=p+np.where(hi,(r-85)/10*(87-t)/5,0)
    return np.where(estimate>=80,p,estimate)

def research_class(values):
    """Paper §2.4 categories; boundary convention explicitly documented."""
    x=np.asarray(values,dtype=float)
    if not np.isfinite(x).all(): raise ValueError("Finite HI required")
    return np.select([x<80,x<90,x<105,x<=130],LABELS[:4],default=LABELS[4])
