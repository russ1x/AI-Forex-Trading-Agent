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
    window.close()
    app.processEvents()
