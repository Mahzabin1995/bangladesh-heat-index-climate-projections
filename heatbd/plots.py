"""Local plots; always label synthetic data and distinguish projections."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

COLORS={"historical":"#334155","rcp26":"#16827c","rcp45":"#db8c24","rcp85":"#b04449"}

def _save(fig,path,label):
    fig.suptitle(label,fontsize=12)
    fig.tight_layout(rect=[0,0,1,.94]); fig.savefig(path,dpi=160); plt.close(fig)

def seasonal_plot(zone,path,label):
    seas=["hot_summer","humid_summer"]
    fig,axs=plt.subplots(2,1,figsize=(10,8))
    for ax,season in zip(axs,seas):
        sub=zone[zone.season==season]
        zones=sorted(sub.zone.unique()); x=np.arange(len(zones))
        for i,sc in enumerate(COLORS):
            vals=sub[sub.scenario==sc].set_index("zone").reindex(zones).mean_hi_f
            ax.bar(x+(i-1.5)*.19,vals,width=.19,label=sc,color=COLORS[sc])
        ax.set(xticks=x,xticklabels=zones,ylabel="Mean HI (°F)",title=season.replace("_"," "))
        ax.tick_params(axis="x",rotation=20); ax.legend(ncol=4,fontsize=8)
        ax.set_ylim(0,max(100,sub.mean_hi_f.max()*1.2))
    _save(fig,path,label)

def station_panels(period,path,label):
    sub=period[period.season=="humid_summer"]; fig,axs=plt.subplots(2,2,figsize=(9,9),sharex=True,sharey=True,layout="constrained")
    vmin,vmax=float(sub.mean_hi_f.min()),float(sub.mean_hi_f.max())
    if vmin==vmax: vmax+=1
    for ax,sc in zip(axs.flat,COLORS):
        g=sub[sub.scenario==sc]
        im=ax.scatter(g.longitude,g.latitude,c=g.mean_hi_f,cmap="YlOrRd",
                       vmin=vmin,vmax=vmax,s=100,edgecolors="#333333")
        ax.set(title=sc,xlabel="Longitude",ylabel="Latitude"); ax.grid(alpha=.2)
    fig.colorbar(im,ax=axs,label="HI (°F)",shrink=.7,pad=.03)
    fig.suptitle(label+" — station points only")
    fig.savefig(path,dpi=160); plt.close(fig)

def zone_densities(seas,path,label):
    a=seas[seas.season=="annual"].groupby(["scenario","zone","year"],as_index=False).mean(numeric_only=True)
    zones=sorted(a.zone.unique()); fig,axs=plt.subplots(2,4,figsize=(14,7))
    low=a.mean_hi_f.min()-2; high=a.mean_hi_f.max()+2; x=np.linspace(low,high,200)
    for ax,zone in zip(axs.flat,zones):
        for sc in COLORS:
            v=a[(a.scenario==sc)&(a.zone==zone)].mean_hi_f.to_numpy()
            if len(v)>=3 and np.std(v)>1e-8:
                ax.plot(x,gaussian_kde(v)(x),color=COLORS[sc],label=sc)
            elif len(v): ax.axvline(np.mean(v),color=COLORS[sc],label=sc)
        ax.set(title=zone,xlabel="Annual mean HI (°F)",ylabel="Density"); ax.legend(fontsize=6)
    for ax in list(axs.flat)[len(zones):]: ax.axis("off")
    _save(fig,path,label)
