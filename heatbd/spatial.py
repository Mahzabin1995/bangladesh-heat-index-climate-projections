"""Station-level GIS exports and optional bounded IDW grid; no fabricated geography."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from matplotlib.path import Path as MPath

def polygons(file):
    obj=json.loads(Path(file).read_text(encoding="utf-8"))
    crs=obj.get("crs")
    if crs is not None: raise ValueError("Supply RFC7946 WGS84 lon/lat GeoJSON without legacy CRS")
    if obj.get("type")=="FeatureCollection": geoms=[f["geometry"] for f in obj["features"]]
    elif obj.get("type")=="Feature": geoms=[obj["geometry"]]
    else: geoms=[obj]
    polys=[]
    for geom in geoms:
        typ=geom.get("type"); coords=geom.get("coordinates")
        if typ=="Polygon": polys.append(coords)
        elif typ=="MultiPolygon": polys.extend(coords)
        else: raise ValueError("Boundary must contain only Polygon/MultiPolygon")
    if not polys: raise ValueError("Empty boundary")
    result=[]
    for poly in polys:
        rings=[]
        for ring in poly:
            arr=np.asarray(ring,float)
            if arr.ndim!=2 or arr.shape[1]!=2 or len(arr)<4 or not np.isfinite(arr).all() or not np.array_equal(arr[0],arr[-1]):
                raise ValueError("Invalid closed 2D polygon ring")
            if (np.abs(arr[:,0])>180).any() or (np.abs(arr[:,1])>90).any(): raise ValueError("Invalid coordinate")
            rings.append(arr)
        if not rings: raise ValueError("Polygon without exterior")
        result.append(rings)
    return result

def mask(points,polys):
    keep=np.zeros(len(points),bool)
    for rings in polys:
        hit=MPath(rings[0]).contains_points(points)
        for hole in rings[1:]: hit &= ~MPath(hole).contains_points(points)
        keep |= hit
    return keep

def distances(query,station):
    """Pairwise great-circle distances (kilometres); arrays lon,lat."""
    q=np.radians(np.asarray(query,float)); s=np.radians(np.asarray(station,float))
    dlat=q[:,None,1]-s[None,:,1]; dlon=q[:,None,0]-s[None,:,0]
    a=np.sin(dlat/2)**2+np.cos(q[:,None,1])*np.cos(s[None,:,1])*np.sin(dlon/2)**2
    return 6371.0088*2*np.arcsin(np.sqrt(np.clip(a,0,1)))

def idw(query,station,values,power=2,max_distance_km=100):
    values=np.asarray(values,float)
    if power<=0 or max_distance_km<=0 or not np.isfinite(values).all() or len(values)!=len(station) or not len(values):
        raise ValueError("Invalid IDW parameters")
    d=distances(query,station)
    out=np.full(len(query),np.nan); nearest=d.min(axis=1)
    for i,row in enumerate(d):
        if nearest[i]>max_distance_km: continue
        hit=row<1e-8
        if hit.any(): out[i]=values[hit].mean(); continue
        use=row<=max_distance_km
        w=1/row[use]**power; out[i]=float(w@values[use]/w.sum())
    return out,nearest

def grid(period,boundary,step=.1,max_km=100):
    if not .01<=step<=2: raise ValueError("Grid spacing must be .01–2 degrees")
    polys=polygons(boundary); pts=np.vstack([p[0] for p in polys])
    xmin,ymin=pts.min(0); xmax,ymax=pts.max(0)
    nx=int(np.ceil((xmax-xmin)/step))+1; ny=int(np.ceil((ymax-ymin)/step))+1
    if nx*ny>200000: raise ValueError("Grid too large; crop boundary or coarsen resolution")
    xx,yy=np.meshgrid(np.arange(xmin,xmax+step,step),np.arange(ymin,ymax+step,step))
    q=np.column_stack([xx.ravel(),yy.ravel()]); q=q[mask(q,polys)]
    if len(q)==0: raise ValueError("Boundary does not contain grid points")
    frames=[]
    for (scenario,season),g in period.groupby(["scenario","season"]):
        values=g.mean_hi_f.to_numpy(float)
        z,d=idw(q,g[["longitude","latitude"]].to_numpy(float),values,max_distance_km=max_km)
        frames.append(pd.DataFrame(dict(longitude=q[:,0],latitude=q[:,1],scenario=scenario,
                         season=season,interpolated_hi_f=z,nearest_station_km=d)))
    return pd.concat(frames,ignore_index=True)

def station_geojson(period,path):
    features=[]
    for row in period.to_dict("records"):
        props={k:(None if pd.isna(v) else v.item() if isinstance(v,np.generic) else v)
               for k,v in row.items() if k not in ("longitude","latitude")}
        features.append(dict(type="Feature",geometry=dict(type="Point",
            coordinates=[float(row["longitude"]),float(row["latitude"])]),properties=props))
    Path(path).write_text(json.dumps(dict(type="FeatureCollection",features=features),
                                       indent=2,allow_nan=False),encoding="utf-8")
