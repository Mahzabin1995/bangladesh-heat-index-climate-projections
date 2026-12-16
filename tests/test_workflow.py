import unittest
import tempfile
import json
from pathlib import Path
import numpy as np
import pandas as pd
from heatbd.heat import heat_index,research_class
from heatbd.data import stations,validate_daily,predictor_names,calendar_days
from heatbd.fixture import synthetic
from heatbd.downscale import screen,fit,run_models,metrics,bounded
from heatbd.trend import mk,bh
from heatbd.aggregate import daily_hi,seasonal,period_summary
from heatbd.spatial import idw,grid,station_geojson,polygons,mask
from heatbd.prepare import convert
from heatbd.run import main

class HeatTests(unittest.TestCase):
    def test_reference_formula(self):
        # 90°F, 70% -> about 105.9°F (Rothfusz).
        self.assertAlmostEqual(float(heat_index((90-32)/1.8,70)),105.9220206,places=5)
        self.assertAlmostEqual(float(heat_index((70-32)/1.8,50,"nws")),69.525,places=3)
    def test_bounds(self):
        self.assertEqual(research_class([79,80,89.9,90,104.9,105,130,130.1]).tolist(),
                         ["below_caution","caution","caution","extreme_caution",
                          "extreme_caution","danger","danger","extreme_danger"])
        for t,r in [(30,101),(30,-1),(np.nan,60)]:
            with self.assertRaises(ValueError): heat_index(t,r)
    def test_nws_adjustment(self):
        temp=(85-32)/1.8
        self.assertGreater(float(heat_index(temp,95,"nws")),float(heat_index(temp,95,"paper")))
        temp=(100-32)/1.8
        self.assertLess(float(heat_index(temp,5,"nws")),float(heat_index(temp,5,"paper")))

class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h,cls.f,m=synthetic(hist_years=(1985,1989),future_years=(2041,2041))
        cls.m=stations(m); cls.p=predictor_names(cls.h)
    def test_calendar(self):
        self.assertEqual(len(calendar_days(2000,2000)),366)
        self.assertEqual(len(calendar_days(2000,2000,"noleap")),365)
    def test_schema_and_coverage(self):
        h,a=validate_daily(self.h,self.m,self.p,"historical",1985,1989)
        self.assertEqual(len(a),7); self.assertTrue((a.coverage==1).all())
        bad=self.h.copy(); bad.loc[0,"rh_pct"]=101
        with self.assertRaises(ValueError): validate_daily(bad,self.m,self.p,"historical",1985,1989)
        with self.assertRaises(ValueError): validate_daily(pd.concat([self.h,self.h.iloc[:1]]),self.m,self.p,"historical",1985,1989)
    def test_missing_future(self):
        with self.assertRaises(ValueError): validate_daily(self.f.iloc[1:],self.m,self.p,"future",2041,2041)
    def test_invalid_coordinates(self):
        bad=self.m.copy(); bad.loc[0,"latitude"]=99
        with self.assertRaises(ValueError): stations(bad)
    def test_model_pipeline(self):
        h,_=validate_daily(self.h,self.m,self.p,"historical",1985,1989)
        f,_=validate_daily(self.f,self.m,self.p,"future",2041,2041)
        pred,met,params,heldout=run_models(h,f,self.p,3)
        self.assertEqual(len(pred),len(f)); self.assertEqual(len(params),14)
        self.assertTrue(pred.rh_pct.between(0,100).all())
        self.assertEqual(len(met),21)
        for row in met[met.target=="temp_c"].itertuples():
            self.assertLess(row.calibration_end,row.validation_start)
        d=daily_hi(h,pred,self.m,"paper"); s=seasonal(d)
        self.assertEqual(set(s.season),{"annual","hot_summer","humid_summer"})
        station,zone=period_summary(s,self.m)
        self.assertTrue(zone[zone.scenario=="historical"].delta_hi_f.eq(0).all())
        a=s.iloc[0]; self.assertEqual(int(sum(a[x] for x in s if x.startswith("days_"))),a.days)

class StatisticalTests(unittest.TestCase):
    def test_train_only_ranking(self):
        tr=pd.DataFrame({"p_a":np.arange(10),"p_b":np.tile([0,1],5),"temp_c":np.arange(10)*2+10})
        ranks=screen(tr,"temp_c",["p_a","p_b"],1)
        self.assertEqual(ranks[0][0],"p_a")
        model=fit(tr,"temp_c",["p_a"])
        np.testing.assert_allclose(model.predict(tr),tr.temp_c)
        self.assertAlmostEqual(metrics(tr.temp_c,model.predict(tr))["r2"],1)
        np.testing.assert_array_equal(bounded(np.array([-1,101,50]),"rh_pct")[0],[0,100,50])
    def test_mk_trends(self):
        y=np.arange(2000,2010); result=mk(y,2*np.arange(10))
        self.assertEqual(result["mk_s"],45); self.assertEqual(result["sen_f_per_decade"],20)
        self.assertLess(result["mk_p"],.01)
        self.assertEqual(mk(y,np.ones(10))["mk_p"],1)
        gap=mk(np.delete(y,4),np.arange(9))
        self.assertEqual(gap["mmk_status"],"gapped_years_no_mmk")
        self.assertIsNone(gap["mmk_p"])
    def test_bh(self):
        np.testing.assert_allclose(bh([.01,.04,.03,np.nan]),[.03,.04,.04,np.nan],equal_nan=True)

class SpatialAdapterTests(unittest.TestCase):
    def test_idw(self):
        z,d=idw([[90,24],[100,30]],[[90,24],[91,24]],[90,100],max_distance_km=150)
        self.assertAlmostEqual(z[0],90); self.assertTrue(np.isnan(z[1]))
    def test_boundary_and_geojson(self):
        poly={"type":"Polygon","coordinates":[[[89,23],[91,23],[91,25],[89,25],[89,23]],
                                               [[89.5,23.5],[90.5,23.5],[90.5,24.5],[89.5,24.5],[89.5,23.5]]]}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"boundary.json"; path.write_text(json.dumps(poly))
            got=mask(np.array([[89.25,23.25],[90,24],[92,24]]),polygons(path))
            np.testing.assert_array_equal(got,[True,False,False])
            df=pd.DataFrame(dict(longitude=[89.25],latitude=[23.25],scenario=["historical"],
                                 season=["annual"],mean_hi_f=[90.]))
            g=grid(df,path,.25,200)
            self.assertTrue(len(g)>0)
            station_geojson(df,Path(tmp)/"out.json")
            self.assertEqual(json.loads((Path(tmp)/"out.json").read_text())["features"][0]["geometry"]["coordinates"],[89.25,23.25])
    def test_converter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); np.savetxt(root/"var.dat",np.ones(365))
            spec=[dict(station_id="x",scenario="rcp26",predictor="p_a",file="var.dat",
                       start_year=2000,end_year=2000,calendar="noleap")]
            m=root/"manifest.json"; m.write_text(json.dumps(spec))
            result,h=convert(m)
            self.assertEqual(len(result),365); self.assertEqual(len(h[0]["sha256"]),64)
            spec[0]["calendar"]="gregorian"; m.write_text(json.dumps(spec))
            with self.assertRaises(ValueError): convert(m)

class IntegrationTests(unittest.TestCase):
    def test_cli_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"demo"
            main(["--synthetic","--historical-years","1985","1989","--future-years","2041","2041",
                  "--max-features","3","--output",str(out)])
            manifest=json.loads((out/"manifest.json").read_text())
            self.assertEqual(manifest["station_count"],7)
            self.assertIn("SYNTHETIC",manifest["data_status"])
            self.assertEqual(json.loads((out/"complete.json").read_text())["status"],"completed")
            self.assertTrue((out/"trend_points.geojson").is_file())


class PlotLayoutTests(unittest.TestCase):
    def test_station_panel_colorbar_does_not_cover_points(self):
        import matplotlib.pyplot as plt
        from unittest import mock
        from heatbd import plots
        rows = [{"scenario": sc, "season": "humid_summer", "station_id": f"S{i}",
                 "longitude": 88.8 + i, "latitude": 22.3 + i * .5, "mean_hi_f": 100.0 + i}
                for sc in plots.COLORS for i in range(4)]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(plots.plt, "close"):
            plots.station_panels(pd.DataFrame(rows), Path(d) / "p.png", "TEST")
            fig = plt.gcf()
            fig.canvas.draw()
            panels = [a for a in fig.axes if a.get_title() in plots.COLORS]
            bar = [a for a in fig.axes if a.get_title() not in plots.COLORS][0]
            bb = bar.get_window_extent()
            for ax in panels:
                self.assertLessEqual(ax.get_window_extent().x1, bb.x0 + 1)
            plt.close("all")
