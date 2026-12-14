"""Klassische und neue Ansichten aus dem lokalen Datenbestand als PNG ausgeben."""
import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from app import application, Window, HERE
from field_filters import Rule
from filter_dialog import FilterDialog


def main():
    app = application()
    window = Window()
    if "live" not in window.info:
        raise SystemExit("Bitte zuerst in der App den MAST-Katalog abrufen.")
    output = HERE/"Beispiele"
    output.mkdir(exist_ok=True)
    window.resize(1360,844)
    window.show()
    def screenshot(name, widget=window):
        for _ in range(3):
            app.processEvents()
        if not widget.grab().save(str(output/(name+".png"))):
            raise OSError("Vorschau konnte nicht gespeichert werden")

    screenshot("Programm")
    filenames = ["01 Entfernung", "02 Sternschwerkraft", "03 Kleine Planeten", "04 Grosse Planeten"]
    for i,filename in enumerate(filenames):
        window.preset(i)
        window.set_refs(4 if i == 0 else 6 if i == 2 else 0)
        app.processEvents()
        window.chart.selected = None
        window.export_png(output/(filename+".png"))
        print(filename,len(window.chart.points))
    for idx,filename,query in ((0,"05 Erdvergleich",""),(1,"06 Emission",""),(2,"07 Transmission",""),
                               (1,"08 Drei heisse Jupiter","WASP-12 b | HD 189733 b | HD 209458 b")):
        window.experiment(idx,query)
        app.processEvents()
        if idx==0:
            screenshot("Erdvergleich im Programm")
        window.chart.selected = None
        window.export_png(output/(filename+".png"))
        print(filename,len(window.chart.points))
    window.experiment(5)
    window.set_rules((Rule("mass_earth","between","0,5","5"), Rule("teq","between","200","370"),
                      Rule("source","eq","NExScI")))
    item = next((it for it in window.visible_rows if it["name"]=="TOI-700 d"), None)
    if item:
        window.select(item)
    screenshot("Eigene Filter")
    filename = "09 Erdmassen und Temperaturfilter"
    window.export_png(output/(filename+".png"))
    print(filename,len(window.chart.points))
    dialog = FilterDialog(window,window.data.items,window.scales(),window.rules)
    dialog.show()
    screenshot("Filterdialog", dialog)
    dialog.close()
    window.navigate(4)
    screenshot("Optionen")
    window.close()


if __name__ == "__main__":
    main()
