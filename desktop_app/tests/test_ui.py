import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from desktop_app.core.storage import Store

def test_desktop_window_builds_without_network(monkeypatch,tmp_path):
    from desktop_app.ui import main_window
    app=QApplication.instance() or QApplication(["desktop-test"])
    monkeypatch.setattr(main_window,"Store",lambda:Store(tmp_path/"ui.sqlite3"))
    window=main_window.MainWindow()
    assert window.stack.count()==7
    assert window.bt_table.columnCount()==6
    assert window.bt_run.isEnabled()
    assert window.positions.columnCount()==9
    assert window.journal.columnCount()==9
    assert window.market_table.columnCount()==10
    assert window.scan_button.isEnabled()
    assert window.min_days.value()==0
    assert window.reset_tz.currentText()=="UTC"
    assert "Minimum trading days: 0 / 0" in window.challenge.text()
    window.scan_complete([{"symbol":"EURUSD=X","price":1.1,"rsi":52.5,"score":75,
        "bias":"LONG","action":"WAIT","timestamp":"2027-01-02T00:00:00Z",
        "mtf":"Unavailable","news":"No verified calendar","reason":"Safety gate blocked entry","error":None}])
    row=next(i for i in range(window.market_table.rowCount())
             if window.market_table.item(i,0).text()=="EURUSD=X")
    assert window.market_table.item(row,7).text()=="WAIT"
    assert window.market_table.item(row,8).text()=="Unavailable"
    assert window.market_table.item(row,9).text()=="#1"

    window.close()
    app.processEvents()
