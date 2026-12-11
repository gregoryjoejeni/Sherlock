"""Sherlock desktop UI: compact assistant first, full intelligence console on demand."""
from PySide6.QtCore import Qt, QTimer, Signal, QObject, QThread, QPoint
from PySide6.QtGui import QAction, QIcon, QPixmap, QPainter, QColor, QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QCheckBox, QComboBox, QLineEdit, QTextEdit, QTabWidget,
    QSystemTrayIcon, QMenu, QMessageBox, QGroupBox, QFormLayout,
    QTableWidget, QTableWidgetItem, QSpinBox, QFrame, QScrollArea,
    QGridLayout, QProgressBar, QDialog, QToolButton, QSizePolicy
)
from .ai import LocalAI
from .screen import ScreenAnalyzer
from .platform import set_startup, platform_name

THEMES = {
    "Midnight": {"bg":"#101522", "panel":"#192235", "panel2":"#202c42", "text":"#edf2fa", "muted":"#9aa9bf", "accent":"#9b8cff", "line":"#2c3a52", "input":"#111a2a"},
    "Light": {"bg":"#f4f6fb", "panel":"#ffffff", "panel2":"#edf1f8", "text":"#172033", "muted":"#65728a", "accent":"#6758d8", "line":"#dce3ef", "input":"#ffffff"},
    "Graphite": {"bg":"#181a1f", "panel":"#22252c", "panel2":"#2c3039", "text":"#f2f3f5", "muted":"#a3a8b3", "accent":"#65c7b4", "line":"#3b404b", "input":"#191c22"},
    "Rose": {"bg":"#21171f", "panel":"#30212d", "panel2":"#3d2a39", "text":"#fff0f6", "muted":"#c6a8b8", "accent":"#ff8db6", "line":"#51394b", "input":"#241a23"},
}
AVATARS = ["🕵️", "🤖", "🦊", "🐼", "🐱", "🦉", "👾", "✨", "🧠", "🚀", "🐺", "🦁"]

class Bridge(QObject):
    updated = Signal(dict)

class Worker(QThread):
    done = Signal(str)
    def __init__(self, fn): super().__init__(); self.fn = fn
    def run(self):
        try: self.done.emit(str(self.fn()))
        except Exception as e: self.done.emit("I couldn't complete that request: " + str(e))

class MetricCard(QFrame):
    def __init__(self, title, symbol):
        super().__init__(); self.setObjectName("metricCard")
        lay = QVBoxLayout(self); lay.setContentsMargins(16,14,16,14); lay.setSpacing(7)
        top=QHBoxLayout(); self.symbol=QLabel(symbol); self.symbol.setObjectName("metricSymbol")
        self.caption=QLabel(title.upper()); self.caption.setObjectName("muted")
        top.addWidget(self.symbol); top.addWidget(self.caption); top.addStretch(); lay.addLayout(top)
        self.value=QLabel("—"); self.value.setObjectName("metricValue"); lay.addWidget(self.value)
        self.bar=QProgressBar(); self.bar.setTextVisible(False); self.bar.setFixedHeight(5); self.bar.setRange(0,100); self.bar.setValue(0); lay.addWidget(self.bar)

class ChatPopup(QWidget):
    """Compact, frameless chat panel. The launcher itself remains a tiny 42px button."""
    def __init__(self, owner):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.owner=owner; self.setObjectName("chatPopup"); self.setFixedSize(370, 520)
        root=QVBoxLayout(self); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        header=QFrame(); header.setObjectName("chatHeader"); h=QHBoxLayout(header); h.setContentsMargins(16,12,12,12)
        self.avatar=QLabel(owner.store.get("bot_avatar","🕵️")); self.avatar.setObjectName("chatAvatar")
        names=QVBoxLayout(); self.name=QLabel(owner.bot_name()); self.name.setObjectName("chatName")
        self.sub=QLabel("Your desktop companion  ·  Ready"); self.sub.setObjectName("muted"); names.addWidget(self.name); names.addWidget(self.sub)
        h.addWidget(self.avatar); h.addLayout(names); h.addStretch()
        expand=QToolButton(); expand.setText("↗"); expand.setToolTip("Open full workspace"); expand.clicked.connect(self.open_full); h.addWidget(expand)
        close=QToolButton(); close.setText("×"); close.clicked.connect(self.hide); h.addWidget(close); root.addWidget(header)
        self.messages=QTextEdit(); self.messages.setReadOnly(True); self.messages.setObjectName("chatMessages"); self.messages.setHtml(f'<p><b>{self.owner.bot_name()}</b></p><p>Hey! I’m here. Ask me something, or open the workspace for your laptop insights.</p>'); root.addWidget(self.messages,1)
        quick=QHBoxLayout(); quick.setContentsMargins(12,5,12,5)
        for label, prompt in [("Laptop status","Give me a summary of my laptop status."),("Explain screen","Explain the text currently visible on my screen.")]:
            b=QPushButton(label); b.setObjectName("quickButton"); b.clicked.connect(lambda checked=False,p=prompt:self.send_prompt(p)); quick.addWidget(b)
        root.addLayout(quick)
        bottom=QHBoxLayout(); bottom.setContentsMargins(12,8,12,12)
        self.input=QLineEdit(); self.input.setPlaceholderText(f"Message {self.owner.bot_name()}…"); self.input.returnPressed.connect(self.send_current)
        send=QPushButton("↑"); send.setObjectName("sendButton"); send.setFixedSize(40,40); send.clicked.connect(self.send_current)
        bottom.addWidget(self.input,1); bottom.addWidget(send); root.addLayout(bottom)
        self.apply_theme()
    def apply_theme(self): self.setStyleSheet(self.owner.stylesheet())
    def show_near_launcher(self):
        self.name.setText(self.owner.bot_name()); self.avatar.setText(self.owner.store.get("bot_avatar","🕵️")); self.apply_theme()
        screen=QApplication.primaryScreen().availableGeometry(); self.move(screen.right()-self.width()-24, screen.bottom()-self.height()-78)
        self.show(); self.raise_(); self.activateWindow(); self.input.setFocus()
    def open_full(self): self.hide(); self.owner.show_workspace()
    def send_current(self):
        text=self.input.text().strip()
        if text: self.input.clear(); self.send_prompt(text)
    def send_prompt(self, prompt):
        self.messages.append(f'<p style="color:#9b8cff"><b>You</b><br>{prompt}</p>')
        self.messages.append(f'<p><b>{self.owner.bot_name()}</b><br><i>Thinking…</i></p>')
        self.owner.ask(prompt, self.on_answer)
    def on_answer(self, answer):
        self.messages.append(f'<p><b>{self.owner.bot_name()}</b><br>{answer.replace(chr(10),"<br>")}</p>')
        self.messages.verticalScrollBar().setValue(self.messages.verticalScrollBar().maximum())

class FloatingLauncher(QWidget):
    def __init__(self, owner):
        super().__init__(None, Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint)
        self.owner=owner; self.setFixedSize(46,46); self.setObjectName("launcher")
        lay=QVBoxLayout(self); lay.setContentsMargins(2,2,2,2)
        self.button=QPushButton(owner.store.get("bot_avatar","🕵️")); self.button.setObjectName("launcherButton"); self.button.setToolTip("Open your assistant"); self.button.clicked.connect(owner.toggle_chat); lay.addWidget(self.button)
        self.refresh(); area=QApplication.primaryScreen().availableGeometry(); self.move(area.right()-60,area.bottom()-92)
    def refresh(self):
        self.button.setText(self.owner.store.get("bot_avatar","🕵️")); self.setStyleSheet(self.owner.stylesheet())

class SherlockWindow(QMainWindow):
    def __init__(self, store, engine):
        super().__init__(); self.store,self.engine=store,engine; self.ai=LocalAI(store); self.screen=ScreenAnalyzer(store)
        self.bridge=Bridge(); self.bridge.updated.connect(self.update_dashboard); engine.subscribe(self.bridge.updated.emit)
        self.setWindowTitle("Sherlock Workspace"); self.resize(1240,850); self.setMinimumSize(980,700)
        self.build_ui(); self.build_tray(); self.chat=ChatPopup(self); self.launcher=FloatingLauncher(self); self.launcher.show()
        self.refresh_settings(); self.apply_theme()
        if self.store.get("startup"):
            try: set_startup(True)
            except Exception: pass
        self.timer=QTimer(self); self.timer.timeout.connect(self.refresh_dashboard); self.timer.start(2000)
        self.periodic=QTimer(self); self.periodic.timeout.connect(self.capture_screen); self.sync_periodic()
        self.hide()  # Start as a background companion; launcher and tray remain available.
    def bot_name(self): return self.store.get("bot_name","Sherlock") or "Sherlock"
    def stylesheet(self):
        t=THEMES.get(self.store.get("theme","Midnight"),THEMES["Midnight"])
        return f'''QWidget{{background:{t['bg']};color:{t['text']};font-family:Segoe UI,Inter,sans-serif;font-size:10pt;}}
        QMainWindow{{background:{t['bg']};}} QFrame#metricCard,QGroupBox,QFrame#panel{{background:{t['panel']};border:1px solid {t['line']};border-radius:15px;}}
        QFrame#chatHeader{{background:{t['panel']};border-bottom:1px solid {t['line']};}} QLabel#muted{{color:{t['muted']};}} QLabel#metricValue{{font-size:25pt;font-weight:750;}} QLabel#metricSymbol{{font-size:17pt;color:{t['accent']};}} QLabel#chatAvatar{{font-size:22pt;}} QLabel#chatName{{font-size:12pt;font-weight:750;}}
        QPushButton{{background:{t['accent']};color:white;border:0;border-radius:9px;padding:9px 14px;font-weight:650;}} QPushButton:hover{{opacity:.85;}} QPushButton#quickButton{{background:{t['panel2']};color:{t['text']};border:1px solid {t['line']};font-size:9pt;padding:7px;}} QPushButton#sendButton{{font-size:17pt;padding:0;}}
        QToolButton{{background:{t['panel2']};border:0;border-radius:8px;padding:7px;color:{t['text']};}} QLineEdit,QTextEdit,QComboBox,QSpinBox{{background:{t['input']};border:1px solid {t['line']};border-radius:9px;padding:9px;color:{t['text']};selection-background-color:{t['accent']};}}
        QTabWidget::pane{{border:1px solid {t['line']};border-radius:12px;top:-1px;}} QTabBar::tab{{background:{t['panel2']};padding:12px 18px;margin-right:4px;border-top-left-radius:8px;border-top-right-radius:8px;}} QTabBar::tab:selected{{background:{t['accent']};color:white;}}
        QProgressBar{{background:{t['panel2']};border:0;border-radius:2px;}} QProgressBar::chunk{{background:{t['accent']};border-radius:2px;}} QTableWidget{{background:{t['panel']};gridline-color:{t['line']};border:1px solid {t['line']};border-radius:10px;}} QHeaderView::section{{background:{t['panel2']};padding:8px;border:0;}}
        QCheckBox{{spacing:8px;}} QGroupBox{{margin-top:12px;padding:14px;font-weight:700;}}'''
    def apply_theme(self):
        self.setStyleSheet(self.stylesheet())
        if hasattr(self,"chat"): self.chat.apply_theme()
        if hasattr(self,"launcher"): self.launcher.refresh()
    def build_ui(self):
        root=QWidget(); outer=QVBoxLayout(root); outer.setContentsMargins(26,22,26,22); outer.setSpacing(16)
        header=QHBoxLayout(); brand=QVBoxLayout(); title=QLabel("SHERLOCK  /  INTELLIGENCE CENTER"); title.setStyleSheet("font-size:20pt;font-weight:850;letter-spacing:2px")
        subtitle=QLabel("A clear picture of what’s happening on your machine."); subtitle.setObjectName("muted"); brand.addWidget(title); brand.addWidget(subtitle); header.addLayout(brand); header.addStretch()
        self.status=QLabel("● CONNECTING"); self.status.setObjectName("muted"); header.addWidget(self.status); outer.addLayout(header)
        self.tabs=QTabWidget(); self.tabs.setDocumentMode(True)
        # Overview
        tab=QWidget(); d=QVBoxLayout(tab); d.setSpacing(16)
        cards=QGridLayout(); cards.setSpacing(12); self.cards=[MetricCard("Processor","◈"),MetricCard("Memory","▦"),MetricCard("Storage","▤"),MetricCard("Battery","ϟ"),MetricCard("Network","⇅")]
        for i,c in enumerate(self.cards): cards.addWidget(c,i//3,i%3)
        d.addLayout(cards)
        lower=QHBoxLayout(); left=QVBoxLayout(); left.addWidget(QLabel("LIVE RECOMMENDATIONS")); self.recs=QTextEdit(); self.recs.setReadOnly(True); self.recs.setMinimumHeight(230); left.addWidget(self.recs)
        right=QVBoxLayout(); right.addWidget(QLabel("TOP RESOURCE USERS")); self.proc=QTableWidget(0,3); self.proc.setHorizontalHeaderLabels(["PROCESS","CPU","MEMORY"]); self.proc.horizontalHeader().setStretchLastSection(True); right.addWidget(self.proc)
        lower.addLayout(left,3); lower.addLayout(right,2); d.addLayout(lower)
        controls=QHBoxLayout(); self.mode=QComboBox(); self.mode.addItems(["automatic","manual"]); self.mode.currentTextChanged.connect(lambda v:self.store.set("automation_mode",v)); controls.addWidget(QLabel("ASSIST MODE")); controls.addWidget(self.mode); controls.addStretch()
        chat=QPushButton("Open assistant chat"); chat.clicked.connect(self.toggle_chat); pause=QPushButton("Pause monitoring"); pause.clicked.connect(self.toggle_monitoring); controls.addWidget(chat); controls.addWidget(pause); d.addLayout(controls)
        self.tabs.addTab(tab,"Overview")
        # Assistant
        tab=QWidget(); a=QVBoxLayout(tab); a.addWidget(QLabel("LOCAL AI ASSISTANT")); self.prompt=QLineEdit(); self.prompt.setPlaceholderText("Ask about your laptop, an error, code, a concept…"); self.prompt.returnPressed.connect(self.ask_ai)
        ask=QPushButton("Ask assistant"); ask.clicked.connect(self.ask_ai); self.answer=QTextEdit(); self.answer.setReadOnly(True); a.addWidget(self.prompt); a.addWidget(ask); a.addWidget(self.answer,1); self.tabs.addTab(tab,"Assistant")
        # Screen intelligence
        tab=QWidget(); sc=QVBoxLayout(tab); self.capture_status=QLabel("Screen intelligence is stopped."); self.capture_status.setObjectName("muted"); sc.addWidget(self.capture_status)
        sc.addWidget(QLabel("Screen content is captured only when enabled. OCR and AI analysis run locally using bundled engines."))
        row=QHBoxLayout(); capture=QPushButton("Capture screen now"); capture.clicked.connect(self.capture_screen); stop=QPushButton("Stop periodic capture"); stop.clicked.connect(self.stop_periodic); row.addWidget(capture); row.addWidget(stop); sc.addLayout(row)
        self.periodic_cb=QCheckBox("Enable periodic screen analysis (visible status indicator)"); self.periodic_cb.stateChanged.connect(self.periodic_changed); sc.addWidget(self.periodic_cb)
        self.screen_output=QTextEdit(); self.screen_output.setReadOnly(True); sc.addWidget(self.screen_output,1); self.tabs.addTab(tab,"Screen intelligence")
        # Personalization and settings
        tab=QWidget(); settings=QVBoxLayout(tab); settings.setSpacing(14)
        identity=QGroupBox("YOUR ASSISTANT IDENTITY"); form=QFormLayout(identity)
        self.botname=QLineEdit(); self.botname.setPlaceholderText("Sherlock"); self.botname.editingFinished.connect(self.save_identity)
        self.avatar=QComboBox(); self.avatar.setMaxVisibleItems(12)
        for av in AVATARS: self.avatar.addItem(av+"   "+av,av)
        self.avatar.currentIndexChanged.connect(self.save_identity)
        self.theme=QComboBox(); self.theme.addItems(list(THEMES)); self.theme.currentTextChanged.connect(self.save_theme)
        form.addRow("Assistant name",self.botname); form.addRow("Launcher avatar",self.avatar); form.addRow("Appearance",self.theme); settings.addWidget(identity)
        perms=QGroupBox("MONITORING & AUTOMATION CONTROLS"); pf=QGridLayout(perms); self.checks={}
        labels={"screen":"Screen intelligence","autoAnswers":"AI answers","cpu":"CPU","ram":"Memory","disk":"Disk","battery":"Battery","network":"Network","processes":"Process insights","autoOptimize":"Safe recommendations","startup":"Start with computer","notifications":"Notifications"}
        for i,(key,label) in enumerate(labels.items()):
            cb=QCheckBox(label); cb.stateChanged.connect(lambda state,k=key:self.setting_changed(k,bool(state))); self.checks[key]=cb; pf.addWidget(cb,i//3,i%3)
        settings.addWidget(perms)
        ai=QGroupBox("LOCAL AI ENGINE"); af=QFormLayout(ai); self.ai_enabled=QCheckBox("Use bundled offline AI (Qwen3 4B)"); self.ai_enabled.stateChanged.connect(lambda v:self.store.set("local_ai_enabled",bool(v)))
        af.addRow(self.ai_enabled); af.addRow(QLabel("AI model and OCR engine are bundled. No Ollama, server, API key, or separate model download is required.")); settings.addWidget(ai)
        self.interval=QSpinBox(); self.interval.setRange(5,300); self.interval.setSuffix(" seconds"); self.interval.valueChanged.connect(lambda v:self.store.set("screen_interval",v)); settings.addWidget(QLabel("Periodic screen interval")); settings.addWidget(self.interval)
        settings.addWidget(QLabel("Automatic mode provides alerts and safe recommendations. It never kills apps, deletes files, disables security, or changes privileged settings.")); settings.addStretch(); self.tabs.addTab(tab,"Personalize & settings")
        about=QWidget(); ab=QVBoxLayout(about); ab.addWidget(QLabel(f"Sherlock desktop companion · {platform_name()} · Local SQLite · Bundled offline AI")); ab.addWidget(QLabel("Background monitoring runs while Sherlock is active. Use the tray menu to quit completely.")); self.tabs.addTab(about,"About")
        outer.addWidget(self.tabs,1); self.setCentralWidget(root)
    def build_tray(self):
        self.tray=QSystemTrayIcon(self); self.tray.setToolTip("Sherlock is running"); menu=QMenu()
        show=QAction("Open intelligence center",self); show.triggered.connect(self.show_workspace)
        chat=QAction("Open assistant chat",self); chat.triggered.connect(self.toggle_chat)
        pause=QAction("Pause / resume monitoring",self); pause.triggered.connect(self.toggle_monitoring)
        quit_=QAction("Quit Sherlock",self); quit_.triggered.connect(self.quit_app)
        for a in (chat,show,pause): menu.addAction(a)
        menu.addSeparator(); menu.addAction(quit_); self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason:self.toggle_chat() if reason==QSystemTrayIcon.ActivationReason.Trigger else None); self.tray.show()
    def toggle_chat(self):
        if self.chat.isVisible(): self.chat.hide()
        else: self.chat.show_near_launcher()
    def show_workspace(self): self.chat.hide(); self.showNormal(); self.raise_(); self.activateWindow()
    def refresh_settings(self):
        s=self.store.all()
        for k,cb in self.checks.items(): cb.blockSignals(True); cb.setChecked(bool(s.get(k))); cb.blockSignals(False)
        self.mode.blockSignals(True); self.mode.setCurrentText(s["automation_mode"]); self.mode.blockSignals(False)
        self.ai_enabled.blockSignals(True); self.ai_enabled.setChecked(s.get("local_ai_enabled",True)); self.ai_enabled.blockSignals(False)
        self.interval.setValue(s["screen_interval"]); self.botname.setText(s.get("bot_name","Sherlock")); self.avatar.setCurrentIndex(max(0,self.avatar.findData(s.get("bot_avatar","🕵️"))))
        self.theme.setCurrentText(s.get("theme","Midnight")); self.periodic_cb.blockSignals(True); self.periodic_cb.setChecked(s["periodic_screen"]); self.periodic_cb.blockSignals(False)
    def save_identity(self):
        name=self.botname.text().strip() or "Sherlock"; self.store.set("bot_name",name); self.store.set("bot_avatar",self.avatar.currentData() or "🕵️")
        self.chat.name.setText(name); self.chat.avatar.setText(self.avatar.currentData() or "🕵️"); self.chat.input.setPlaceholderText(f"Message {name}…"); self.launcher.refresh()
    def save_theme(self,value): self.store.set("theme",value); self.apply_theme()
    def setting_changed(self,key,value):
        self.store.set(key,value)
        if key=="startup":
            try: self.tray.showMessage("Sherlock", "Startup setting updated: "+set_startup(value))
            except Exception as e: self.store.set("startup",False); self.refresh_settings(); QMessageBox.warning(self,"Startup setup",str(e))
        if key in ("screen","autoAnswers") and not value: self.stop_periodic()
    def update_dashboard(self,x):
        keys=["cpu","ram","disk","battery"]
        for i,k in enumerate(keys):
            v=x.get(k); enabled=self.store.get(k,True); self.cards[i].value.setText(f"{v:.0f}%" if v is not None else ("Disabled" if not enabled else "N/A")); self.cards[i].bar.setValue(int(v or 0))
        net=(x.get("net_sent_rate",0)+x.get("net_recv_rate",0))/1024; self.cards[4].value.setText(f"{net:.0f} KB/s" if self.store.get("network") else "Disabled"); self.cards[4].bar.setValue(min(100,int(net/100)))
        recs=x.get("recommendations",[]); self.recs.setPlainText("\n\n".join(f"{r['level'].upper()}  ·  {r['title']}\n{r['detail']}\nMode: {r['mode']}" for r in recs) or "All clear. No unusual resource activity detected.")
        ps=x.get("top_processes",[]); self.proc.setRowCount(len(ps))
        for i,p in enumerate(ps):
            for j,v in enumerate((p["name"],f"{p['cpu']:.1f}%",f"{p['ram_mb']:.0f} MB")): self.proc.setItem(i,j,QTableWidgetItem(str(v)))
        self.status.setText("● MONITORING ACTIVE" if self.engine.running() else "● MONITORING PAUSED")
    def refresh_dashboard(self):
        if self.engine.latest: self.update_dashboard(self.engine.latest)
    def toggle_monitoring(self):
        if self.engine.running(): self.engine.stop()
        else: self.engine.start()
        self.status.setText("● MONITORING ACTIVE" if self.engine.running() else "● MONITORING PAUSED")
    def ask(self,prompt,callback=None):
        def work():
            if prompt.lower().startswith("give me a summary of my laptop status"):
                x=self.engine.latest or {}; return "CPU: {} · RAM: {} · Disk: {} · Battery: {}".format(x.get("cpu","N/A"),x.get("ram","N/A"),x.get("disk","N/A"),x.get("battery","N/A"))
            return self.ai.ask(prompt)
        self.worker=Worker(work)
        if callback: self.worker.done.connect(callback)
        else: self.worker.done.connect(self.answer.setPlainText)
        self.worker.start()
    def ask_ai(self):
        prompt=self.prompt.text().strip()
        if not prompt:return
        self.prompt.clear(); self.answer.setPlainText("Thinking…"); self.ask(prompt)
    def capture_screen(self):
        s=self.store.all()
        if not s["screen"] or not s["autoAnswers"]: self.capture_status.setText("Enable screen intelligence and AI answers in settings first."); return
        self.capture_status.setText("● SCREEN ANALYSIS ACTIVE — visible capture"); self.screen_output.setPlainText("Capturing and running local OCR…")
        def work():
            text=self.screen.capture_and_ocr()
            return "EXTRACTED TEXT:\n"+text+("\n\nAI ANALYSIS:\n"+self.ai.analyze_screen(text) if self.store.get("local_ai_enabled", True) else "")
        self.worker=Worker(work); self.worker.done.connect(self.screen_done); self.worker.start()
    def screen_done(self,text): self.screen_output.setPlainText(text); self.capture_status.setText("● PERIODIC ANALYSIS ACTIVE" if self.periodic.isActive() else "Screen capture completed.")
    def periodic_changed(self,state): self.store.set("periodic_screen",bool(state)); self.sync_periodic()
    def sync_periodic(self):
        s=self.store.all()
        if s["periodic_screen"] and s["screen"] and s["autoAnswers"]: self.periodic.start(s["screen_interval"]*1000); self.capture_status.setText("● PERIODIC SCREEN ANALYSIS ACTIVE")
        else: self.periodic.stop(); self.capture_status.setText("Screen analysis stopped.")
    def stop_periodic(self):
        self.periodic.stop(); self.periodic_cb.blockSignals(True); self.periodic_cb.setChecked(False); self.periodic_cb.blockSignals(False); self.store.set("periodic_screen",False); self.capture_status.setText("Screen analysis stopped.")
    def closeEvent(self,event): event.ignore(); self.hide(); self.tray.showMessage("Sherlock", "Still running in the background. Use the tray menu to quit.")
    def quit_app(self):
        self.stop_periodic(); self.engine.stop(); self.tray.hide(); self.launcher.close(); self.chat.close(); QApplication.quit()
