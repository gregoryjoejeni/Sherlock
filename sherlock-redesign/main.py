import sys
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtGui import QIcon
from sherlock.db import SettingsStore
from sherlock.engine import MonitoringEngine
from sherlock.ui import SherlockWindow

def main():
    app=QApplication(sys.argv)
    app.setApplicationName("Sherlock"); app.setOrganizationName("Sherlock"); app.setQuitOnLastWindowClosed(False)
    # Prevent accidental duplicate background agents.
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
    socket=QLocalSocket(); socket.connectToServer("sherlock-desktop-instance")
    if socket.waitForConnected(250):
        socket.write(b"show"); socket.flush(); socket.waitForBytesWritten(250); return 0
    server=QLocalServer(); QLocalServer.removeServer("sherlock-desktop-instance"); server.listen("sherlock-desktop-instance")
    store=SettingsStore(); engine=MonitoringEngine(store); window=SherlockWindow(store,engine); engine.start()
    # Explicit first-run welcome: launcher is the normal interaction surface afterwards.
    if store.get("first_run",True):
        store.set("first_run",False); window.chat.show_near_launcher()
    return app.exec()

if __name__=="__main__": sys.exit(main())
