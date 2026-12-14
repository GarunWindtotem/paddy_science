"""Offline-Tests der Diagramme und Bedienelemente mit einer kleinen temporären DB."""
import csv
import os
from pathlib import Path
import tempfile
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest

from app import Window, application
from field_filters import FIELDS, Rule
from filter_dialog import FilterDialog
from catalog import Filters, PRESETS, band, export_csv, eligible, EXPERIMENTS
from database import COLUMNS, save
from solar import SOLAR, RADIUS_FACTOR, LJ_PER_PC, references
from options import Settings, load_settings
from plot import spread


def row(name, cat, rp=.17, period=10, teq=282, distance=100):
    values = dict.fromkeys(COLUMNS)
    values.update(Planet_Name=name, Catalog_Name=cat, Rp=rp, Period=period, Teq=teq,
                  log10g_s=4.4, Distance=distance, Teff=5250)
    return values


class MathTests(unittest.TestCase):
    def test_strict_filter_before_rounding(self):
        items = [{"radius":r,"disposition":None} for r in (1.9999,2,2.00001,None)]
        self.assertEqual(Filters().apply(items), items[0:1])
        self.assertEqual(Filters(op=">").apply(items),items[2:3])
        self.assertEqual(Filters(op="").apply(items),items)

    def test_temperatures(self):
        self.assertEqual([band(t) for t in (None,272,273,278,283,284,292,373,374)], [4,0,3,3,3,2,2,2,1])
        old = Settings(center=287)
        self.assertEqual([band(t,old) for t in (None,272,273,281,282,292,293,373,374)], [4,0,2,2,3,3,2,2,1])

    def test_reference(self):
        self.assertEqual([x.name for x in SOLAR], ["Merkur","Venus","Erde","Mars","Jupiter","Neptun"])
        self.assertAlmostEqual(SOLAR[2].radius,1)
        self.assertAlmostEqual(SOLAR[2].logg,4.438,3)
        self.assertAlmostEqual(SOLAR[4].radius,71_492/6_378.1)
        self.assertEqual(round(SOLAR[2].teq),278)
        self.assertAlmostEqual(LJ_PER_PC,3.26156)
        self.assertTrue(2.01 < .18*RADIUS_FACTOR < 2.02)
        old = Settings(earth_km=6371,jupiter_km=69911)
        self.assertTrue(1.97 < .18*old.factor < 1.98)
        self.assertAlmostEqual(references(old)[4].radius,69_911/6_371)

    def test_radius_boundary_depends_on_convention(self):
        from database import record
        raw = row("Übergang b","nexsci",rp=.18)
        old = record(raw, settings=Settings(earth_km=6371,jupiter_km=69911))
        modern = record(raw)
        self.assertEqual(Filters().apply([old,modern]), [old])
        self.assertEqual(old["raw"]["Rp"],modern["raw"]["Rp"])

    def test_earth_filter_requires_both_measurements_and_is_inclusive(self):
        items = [dict(disposition=None,radius=r,teq=t) for r,t in
                 [(0.8,248),(1.25,308),(0.7999,278),(1.2501,278),
                  (1,247),(1,309),(None,278),(1,None),(1.1,278)]]
        self.assertEqual(Filters(earth=True,op="").apply(items),[items[0],items[1],items[-1]])
        self.assertEqual(Filters(earth=True,op="",temperature=3).apply(items),[items[-1]])

    def test_highlight_can_cross_temperature_limits(self):
        s = Settings(width=12)
        self.assertEqual(band(270,s),3)
        item = {"disposition":None,"radius":1,"teq":270}
        self.assertEqual(Filters(temperature=0,settings=s).apply([item]),[item])
        self.assertEqual(Filters(temperature=2,settings=s).apply([item]),[])
        self.assertEqual(Filters(temperature=3,settings=s).apply([item]),[item])
        item["teq"] = None
        self.assertEqual(Filters(temperature=4,settings=s).apply([item]),[item])

    def test_null_values_and_log(self):
        values = dict(snr15=0, snr5=None, kmag=-1, teq=272)
        self.assertTrue(eligible(values,"kmag","snr15",False,False))
        self.assertFalse(eligible(values,"kmag","snr15"))
        self.assertFalse(eligible(values,"snr5","teq",False,False))

    def test_reference_label_spacing(self):
        labels = spread([15,17,50,53,54,55],10,170)
        self.assertGreaterEqual(labels[0],10)
        self.assertLessEqual(labels[-1],170)
        self.assertTrue(all(b-a >= 19.999 for a,b in zip(labels,labels[1:])))


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = application()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        path = self.folder/"test.db"
        data = [row("Kepler-452 b","nexsci",period=384,teq=286),
                row("TOI-700 d","nexsci",period=37), row("TOI 700.02","toi",period=37.001),
                row("TOI-7009 b","nexsci",period=2), dict(row("Hot b","nexsci",rp=.88,period=1,teq=900), Mp=.01),
                row("Kepler-452 b","exoplanets.org",period=384,teq=270),
                row("Missing b","exoplanets.org",period=None),
                row("TOI 999.01","toi",period=11,teq=0)]
        save(path,"live",data,{"TOI 999.01":("FP",11,None,"142")})
        save(path,"archive",data[:1])
        w = self.w = Window(path)
        w.resize(980,620)
        w.show()
        self.app.processEvents()
        self.addCleanup(w.close)

    def test_navigation_and_filter(self):
        w = self.w
        self.assertEqual(len(w.chart.points),3)
        self.assertEqual(w.selected["teq"],286)
        w.catalog.setCurrentIndex(w.catalog.findData("exoplanets.org"))
        self.assertEqual(w.selected["teq"],270)
        w.reset()
        w.example("TOI-700")
        self.assertEqual([it["name"] for it in w.visible_rows],["TOI-700 d"])
        self.assertEqual(w.selected["count"],2)
        w.dataset.setCurrentIndex(1)
        self.assertFalse(w.chart.points)
        w.reset()
        self.assertEqual(len(w.visible_rows),1)

    def test_free_filters_replace_all_quick_filters_then_restore_them(self):
        w = self.w
        w.experiment(0)
        w.search.setText("Kepler")
        w.catalog.setCurrentIndex(w.catalog.findData("exoplanets.org"))
        w.temperature.setCurrentIndex(1)
        w.transits.setChecked(True)
        w.review.setCurrentIndex(1)
        self.assertFalse(w.visible_rows)
        w.set_rules((Rule("mass_earth","between","3,1","3.2"),Rule("status","eq","Falsch positiv")),True)
        self.assertEqual({item["name"] for item in w.visible_rows},{"Hot b","TOI 999.01"})
        self.assertEqual(len(w.chart.points),1)
        self.assertIn("ODER",w.filter_text())
        self.assertNotIn("Erdvergleich",w.filter_text())
        self.assertFalse(w.quick_bar.isVisible() or w.review.isVisible() or w.hide_false.isVisible())
        w.navigate(1)
        self.assertFalse(w.review.isVisible())
        self.assertEqual(w.model.rowCount(),2)
        w.navigate(0)
        w.preset(2)
        self.assertEqual(len(w.chart.points),2)
        w.experiment(0)
        self.assertEqual(len(w.visible_rows),2)
        w.end_filter.click()
        self.assertTrue(w.quick_bar.isVisible())
        self.assertFalse(w.visible_rows)
        self.assertTrue(w.earth.isChecked() and w.transits.isChecked())
        self.assertEqual(w.catalog.currentData(),"exoplanets.org")
        self.assertEqual(w.review.currentIndex(),1)
        self.assertIn("Kepler",w.filter_text())
        self.assertEqual(w.temperature.currentIndex(),1)

    def test_filter_dialog_submit_cancel_clear_and_export(self):
        from unittest.mock import patch
        w = self.w
        def edit():
            dialog = self.app.activeModalWidget()
            first = dialog.rows[0]
            first.field.setCurrentIndex(first.field.findData("mass_earth"))
            first.operator.setCurrentIndex(first.operator.findData("between"))
            first.first.setText("4")
            first.second.setText("3")
            results.append(dialog.apply.isEnabled())
            first.first.setText("2,5")
            first.second.setText("4")
            dialog.add.click()
            second = dialog.rows[1]
            second.field.setCurrentIndex(second.field.findData("source"))
            second.choice.setCurrentIndex(second.choice.findData("NExScI"))
            dialog.preview()
            results.append(dialog.result.text())
            dialog.apply.click()
            if dialog.isVisible():
                dialog.reject()
        results = []
        QTimer.singleShot(0, edit)
        w.filter_button.click()
        self.assertFalse(results[0])
        self.assertIn("1 Punkt im Diagramm",results[1])
        self.assertEqual(w.selected["name"],"Hot b")
        self.assertEqual(w.scales()[:2],("logg","period"))
        self.assertIn("UND",w.filter_summary.full_text)
        self.assertEqual(w.filter_text(),w.filter_summary.full_text)
        target = self.folder/"frei.png"
        with patch.object(w.chart,"export",wraps=w.chart.export) as export:
            w.export_png(target)
            args = export.call_args.args
            self.assertEqual(args[2],w.filter_text())
            self.assertNotIn("R < 2",args[1])
            self.assertIn("317,828407",args[1])
        self.assertGreater(QImage(str(target)).height(),1640)
        QTimer.singleShot(0,lambda:self.app.activeModalWidget().reject())
        w.filter_button.click()
        self.assertEqual(len(w.rules),2)
        QTimer.singleShot(0,lambda:self.app.activeModalWidget().clear_active())
        w.filter_button.click()
        self.assertFalse(w.rules)
        self.assertIn("R < 2",w.filter_text())
        self.assertEqual(len(w.chart.points),3)

    def test_editor_roundtrip_all_columns_and_categorical_preview(self):
        w = self.w
        rules = [Rule(key,"present") for key in FIELDS]
        d = FilterDialog(w,w.data.items,("name_id","source_id",False,False),rules,True)
        self.addCleanup(d.close)
        d.show()
        self.app.processEvents()
        self.assertEqual(d.preview(),tuple(rules))
        self.assertIn(f"{len(w.data.items)} Punkte",d.result.text())
        d.rows[-1].remove.click()
        self.assertEqual(d.preview(),tuple(rules[:-1]))
        d.mode.setCurrentIndex(0)
        d.preview()
        self.assertIn("0 Punkte",d.result.text())
        w.set_rules([Rule("name","eq","Hot b")])
        w.dataset.setCurrentIndex(1)
        self.assertFalse(w.visible_rows)
        self.assertTrue(w.rules)
        w.reset()
        self.assertFalse(w.rules)
        self.assertEqual(len(w.visible_rows),1)

    def test_rules_follow_recalculated_values_and_keep_full_text(self):
        w = self.w
        w.set_rules((Rule("radius","lt","1.88"),))
        self.assertFalse(w.visible_rows)
        w.apply_settings(Settings(earth_km=6371,jupiter_km=69911))
        self.assertTrue(w.visible_rows)
        self.assertIn("Radius",w.filter_text())
        w.set_rules((Rule("name","contains","Wert " * 20 + "Ende"),))
        self.assertIn("Ende",w.filter_summary.full_text)
        self.assertFalse(w.visible_rows)
        self.assertFalse(w.save_plot.isEnabled())

    def test_export_zoom_and_pick(self):
        w = self.w
        x,y,obj = next((x,y,obj) for x,y,obj in w.chart.hot if isinstance(obj,dict) and obj["name"]=="TOI-7009 b")
        from PySide6.QtCore import QPoint
        QTest.mouseClick(w.chart, Qt.MouseButton.LeftButton, pos=QPoint(round(x),round(y)))
        self.assertEqual(w.selected["name"],obj["name"])
        w.chart.zoom(.7)
        self.assertNotEqual(w.chart.view,w.chart.base)
        w.chart.home()
        self.assertEqual(w.chart.view,w.chart.base)
        for i,(_,axis,op,limit) in enumerate(PRESETS):
            w.preset(i)
            self.assertEqual((w.axis.currentData(),w.operator.currentData(),w.radius.value()),(axis,op,limit))
            w.set_refs(6)
            self.assertEqual(len(w.chart.refs),6)
            self.app.processEvents()
            w.chart.export(self.folder/"plot.png","Test")
            self.assertEqual(QImage(str(self.folder/"plot.png")).width(),2880)
        export_csv(self.folder/"test.csv",w.visible_rows)
        with (self.folder/"test.csv").open(encoding="utf-8-sig") as file:
            table = list(csv.reader(file,delimiter=";"))
        self.assertEqual(table[1][0],"Hot b")
        self.assertIn(",",table[1][1])

    def test_review_and_layout(self):
        w = self.w
        w.review_rows(3)
        self.assertEqual(len(w.visible_rows),1)
        self.assertEqual(w.selected["status"],"Falsch positiv")
        w.navigate(0)
        self.assertEqual(len(w.visible_rows),1)
        self.assertTrue(w.review.isVisible())
        self.app.processEvents()
        self.assertLess(w.operator.geometry().right(),w.radius.geometry().left())
        self.assertLess(w.dataset.geometry().right(),w.timestamp.geometry().left())
        w.reset()
        w.set_refs(0)
        self.assertEqual(w.chart.refs,[])
        w.navigate(1)
        for i in range(w.model.columnCount()):
            w.table.sortByColumn(i,Qt.SortOrder.DescendingOrder)
            self.app.processEvents()
            self.assertIs(w.model.items[w.table.currentIndex().row()],w.selected)

    def test_swap_filters_and_text_axes(self):
        w = self.w
        w.swap.click()
        self.assertEqual(w.scales(),("period","logg",True,False))
        w.xlog.click()
        w.swap.click()
        self.assertEqual(w.scales(),("logg","period",False,False))
        w.search.setText("TOI-700 d | Kepler-452 b")
        w.filter()
        self.assertEqual(len(w.visible_rows),2)
        w.axis.setCurrentIndex(w.axis.findData("name_id"))
        w.yaxis.setCurrentIndex(w.yaxis.findData("source_id"))
        self.assertFalse(w.xlog.isEnabled() or w.ylog.isEnabled())
        self.assertEqual(len(w.chart.points),2)
        w.navigate(1)
        self.assertEqual(w.table.horizontalHeader().logicalIndex(0),0)

    def test_experiments_and_knowledge(self):
        w = self.w
        for i,(_,x,y) in enumerate(EXPERIMENTS):
            w.experiment(i)
            self.assertEqual(w.scales()[:2], (x,y))
            self.assertEqual(w.earth.isChecked(), i==0)
            self.assertEqual(w.transits.isChecked(), i in (1,2,3,4,8))
            if i==0:
                self.assertEqual(w.chart.refs,[SOLAR[2]])
                self.assertEqual(w.scales()[2:],(False,False))
        w.show_knowledge(1)
        for key in COLUMNS:
            self.assertIn(key,w.help.toPlainText())

    def test_apply_and_restart(self):
        w = self.w
        w.catalog.setCurrentIndex(w.catalog.findData("exoplanets.org"))
        w.navigate(4)
        w.settings_page.mode.setCurrentIndex(1)
        w.settings_page.controls["center"].setValue(270)
        w.settings_page.controls["lj_per_pc"].setValue(3.2)
        w.settings_page.apply.click()
        self.assertEqual(w.settings,load_settings(w.settings_path))
        self.assertEqual(w.catalog.currentData(),"exoplanets.org")
        self.assertEqual(w.selected["band"],3)
        self.assertAlmostEqual(w.selected["radius"],.17*69911/6371)
        self.assertEqual(w.selected["distance"],320)
        new=Window(w.path)
        self.addCleanup(new.close)
        self.assertEqual(w.settings,new.settings)
        self.assertIn("270",new.temperature.itemText(4))

    def test_explicit_recovery_after_invalid_json(self):
        self.w.settings_path.write_text("invalid",encoding="utf-8")
        window=Window(self.w.path)
        self.addCleanup(window.close)
        self.assertTrue(window.config_error)
        self.assertEqual(self.w.settings_path.read_text(encoding="utf-8"),"invalid")
        window.settings_page.apply.click()
        self.assertFalse(window.config_error)
        self.assertEqual(load_settings(self.w.settings_path),Settings())
