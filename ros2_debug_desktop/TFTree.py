import sys
import os
import subprocess
import atexit
import signal
import tempfile
import glob
from datetime import datetime

# ==========================================
# CRITICAL FIX FOR UBUNTU 22.04 / WHITE SCREEN
# ==========================================
# 1. Force Qt to use X11 (xcb) instead of Wayland
os.environ["QT_QPA_PLATFORM"] = "xcb"
# 2. Disable GPU and Sandbox (Required for WebEngine on Linux)
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu --no-sandbox"

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QLabel, 
    QPushButton, QScrollArea, QLineEdit, QDoubleSpinBox, 
    QApplication, QFrame, QCheckBox, QProgressBar, QSizePolicy
)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer, QThread, QUrl

# --- CHECK FOR WEB ENGINE (REQUIRED FOR PDF) ---
PDF_IN_APP_SUPPORT = False
try:
    from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEngineSettings
    PDF_IN_APP_SUPPORT = True
except ImportError:
    print("WARNING: PyQtWebEngine not found. Install: pip install PyQtWebEngine")

# --- GLOBAL PROCESS MANAGER ---
ACTIVE_PROCESSES = []

def cleanup_all_processes():
    global ACTIVE_PROCESSES
    for process in ACTIVE_PROCESSES:
        if process.poll() is None:
            try:
                if os.name != 'nt':
                    os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                else:
                    process.terminate()
            except:
                try: process.kill()
                except: pass
    ACTIVE_PROCESSES.clear()

atexit.register(cleanup_all_processes)

# ==========================================
# WORKER: PDF GENERATOR (Background Thread)
# ==========================================
class PdfGeneratorWorker(QThread):
    finished = pyqtSignal(str, str) # status_msg, file_path
    
    def run(self):
        try:
            # Create a dedicated temp dir to avoid file locking issues
            with tempfile.TemporaryDirectory() as temp_dir:
                # view_frames listens to TF for 5 seconds
                cmd = ['ros2', 'run', 'tf2_tools', 'view_frames']
                subprocess.run(
                    cmd, 
                    cwd=temp_dir, 
                    stdout=subprocess.DEVNULL, 
                    stderr=subprocess.DEVNULL, 
                    timeout=15
                )
                
                # Find generated PDF
                pdf_files = glob.glob(os.path.join(temp_dir, '*.pdf'))
                if pdf_files:
                    # Move to a stable path in CWD so Viewer can reload it
                    target_path = os.path.join(os.getcwd(), 'current_tree.pdf')
                    import shutil
                    shutil.copy(pdf_files[0], target_path)
                    self.finished.emit("Updated", target_path)
                else:
                    self.finished.emit("Error: No TF Data Received", "")
        except Exception as e:
            self.finished.emit(f"Error: {str(e)}", "")

# ==========================================
# WIDGET: SINGLE TF PUBLISHER
# ==========================================
class TFFrameWidget(QFrame):
    delete_requested = pyqtSignal(object)
    
    def __init__(self):
        super().__init__()
        self.frame_active = False
        self.process = None
        self.setup_ui()
        
    def setup_ui(self):
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet("""
            TFFrameWidget {
                background-color: #2b2b2b;
                border: 1px solid #3d3d3d;
                border-radius: 6px;
                margin-bottom: 4px;
            }
            QLabel { color: #aaaaaa; font-weight: bold; font-size: 11px; }
            QLineEdit { 
                background-color: #1e1e1e; color: white; border: 1px solid #555; 
                padding: 3px; border-radius: 3px; font-size: 12px;
            }
            QDoubleSpinBox {
                background-color: #1e1e1e; color: white; border: 1px solid #555;
                padding: 2px; border-radius: 3px; font-size: 12px;
            }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(5)
        layout.setContentsMargins(8, 8, 8, 8)
        
        # Names
        row1 = QHBoxLayout()
        self.child_edit = QLineEdit(); self.child_edit.setPlaceholderText("Child")
        self.parent_edit = QLineEdit(); self.parent_edit.setPlaceholderText("Parent")
        row1.addWidget(QLabel("Child:")); row1.addWidget(self.child_edit, 1)
        row1.addWidget(QLabel("Parent:")); row1.addWidget(self.parent_edit, 1)
        layout.addLayout(row1)
        
        # Translation
        row2 = QHBoxLayout()
        self.x = self._make_spin("x"); row2.addWidget(self.x)
        self.y = self._make_spin("y"); row2.addWidget(self.y)
        self.z = self._make_spin("z"); row2.addWidget(self.z)
        layout.addLayout(row2)
        
        # Rotation
        row3 = QHBoxLayout()
        self.r = self._make_spin("r", is_angle=True); row3.addWidget(self.r)
        self.p = self._make_spin("p", is_angle=True); row3.addWidget(self.p)
        self.yw = self._make_spin("y", is_angle=True); row3.addWidget(self.yw)
        layout.addLayout(row3)
        
        # Buttons
        row4 = QHBoxLayout()
        self.btn_act = QPushButton("Start")
        self.btn_act.setCursor(Qt.PointingHandCursor)
        self.btn_act.clicked.connect(self.toggle)
        self.btn_act.setStyleSheet("QPushButton { background-color: #4a9eff; color: white; border: none; padding: 5px; border-radius: 3px; font-weight: bold; } QPushButton:hover { background-color: #3b8ee0; }")
        
        self.btn_del = QPushButton("X")
        self.btn_del.setCursor(Qt.PointingHandCursor)
        self.btn_del.setFixedWidth(30)
        self.btn_del.clicked.connect(lambda: self.delete_requested.emit(self))
        self.btn_del.setStyleSheet("QPushButton { background-color: #e74c3c; color: white; border: none; padding: 5px; border-radius: 3px; } QPushButton:hover { background-color: #c0392b; }")
        
        row4.addWidget(self.btn_act, 1)
        row4.addWidget(self.btn_del, 0)
        layout.addLayout(row4)
        self.setLayout(layout)
        
    def _make_spin(self, prefix, is_angle=False):
        sb = QDoubleSpinBox()
        sb.setRange(-1000.0, 1000.0)
        if is_angle: sb.setRange(-3.141, 3.141)
        sb.setSingleStep(0.1)
        sb.setButtonSymbols(QDoubleSpinBox.NoButtons)
        sb.setPrefix(f"{prefix}: ")
        sb.setDecimals(2)
        return sb
        
    def toggle(self):
        if self.frame_active: self.stop()
        else: self.start()
            
    def start(self):
        child = self.child_edit.text().strip()
        parent = self.parent_edit.text().strip()
        if not child or not parent: return
        
        cmd = [
            'ros2', 'run', 'tf2_ros', 'static_transform_publisher',
            str(self.x.value()), str(self.y.value()), str(self.z.value()),
            str(self.yw.value()), str(self.p.value()), str(self.r.value()), 
            parent, child
        ]
        try:
            self.process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=os.setsid if os.name != 'nt' else None)
            global ACTIVE_PROCESSES
            ACTIVE_PROCESSES.append(self.process)
            self.frame_active = True
            self.btn_act.setText("Stop")
            self.btn_act.setStyleSheet("background-color: #27ae60; color: white; border: none; padding: 5px; border-radius: 3px; font-weight: bold;")
            self._set_inputs_enabled(False)
        except Exception: pass

    def stop(self):
        if self.process:
            global ACTIVE_PROCESSES
            if self.process in ACTIVE_PROCESSES: ACTIVE_PROCESSES.remove(self.process)
            try:
                if os.name != 'nt': os.killpg(os.getpgid(self.process.pid), signal.SIGTERM)
                else: self.process.terminate()
            except: pass
            self.process = None
        self.frame_active = False
        self.btn_act.setText("Start")
        self.btn_act.setStyleSheet("background-color: #4a9eff; color: white; border: none; padding: 5px; border-radius: 3px; font-weight: bold;")
        self._set_inputs_enabled(True)

    def _set_inputs_enabled(self, val):
        self.child_edit.setEnabled(val)
        self.parent_edit.setEnabled(val)
        self.x.setEnabled(val); self.y.setEnabled(val); self.z.setEnabled(val)
        self.r.setEnabled(val); self.p.setEnabled(val); self.yw.setEnabled(val)

# ==========================================
# MAIN APPLICATION
# ==========================================
class TFTreeWidget(QWidget):
    def __init__(self, *args, **kwargs):
        super().__init__()
        self.setWindowTitle("ROS 2 TF Command Station")
        self.resize(1300, 800)
        self.setStyleSheet("background-color: #1e1e1e;")
        
        main_layout = QHBoxLayout(self)
        splitter = QSplitter(Qt.Horizontal)
        
        # --- LEFT PANEL: PUBLISHERS ---
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        header_l = QLabel("TF Publishers")
        header_l.setStyleSheet("color: #4a9eff; font-size: 16px; font-weight: bold; padding: 10px;")
        header_l.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(header_l)
        
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { border: none; background-color: #1e1e1e; }")
        self.container = QWidget()
        self.container.setStyleSheet("background-color: #1e1e1e;")
        self.tf_layout = QVBoxLayout(self.container)
        self.tf_layout.setAlignment(Qt.AlignTop)
        self.scroll.setWidget(self.container)
        left_layout.addWidget(self.scroll)
        
        self.add_btn = QPushButton("+ New Transform")
        self.add_btn.setCursor(Qt.PointingHandCursor)
        self.add_btn.clicked.connect(self.add_creator)
        self.add_btn.setStyleSheet("QPushButton { background-color: #353535; color: #4a9eff; border: 1px dashed #4a9eff; border-radius: 5px; padding: 10px; font-weight: bold; } QPushButton:hover { background-color: #404040; }")
        left_layout.addWidget(self.add_btn)
        self.add_creator()
        
        # --- RIGHT PANEL: LIVE TREE + TOOLS ---
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)
        
        # 1. TOP TOOLBAR (Utilities + Refresh)
        toolbar = QWidget()
        toolbar.setStyleSheet("background-color: #252525; border-bottom: 1px solid #3d3d3d;")
        tb_layout = QHBoxLayout(toolbar)
        tb_layout.setContentsMargins(10, 5, 10, 5)
        
        # Label
        tb_lbl = QLabel("Live TF Tree")
        tb_lbl.setStyleSheet("color: #2ecc71; font-weight: bold; font-size: 14px;")
        tb_layout.addWidget(tb_lbl)
        tb_layout.addStretch()

        # Utility Buttons
        btn_style = "QPushButton { background-color: #353535; color: white; border: 1px solid #555; padding: 4px 10px; border-radius: 4px; } QPushButton:hover { background-color: #4a9eff; border-color: #4a9eff; }"
        
        self.btn_graph = QPushButton("rqt_graph")
        self.btn_graph.setStyleSheet(btn_style)
        self.btn_graph.clicked.connect(lambda: self.launch_tool("rqt_graph"))
        tb_layout.addWidget(self.btn_graph)
        
        self.btn_reconf = QPushButton("rqt_reconfigure")
        self.btn_reconf.setStyleSheet(btn_style)
        self.btn_reconf.clicked.connect(lambda: self.launch_tool("rqt_reconfigure"))
        tb_layout.addWidget(self.btn_reconf)
        
        # Divider
        line = QFrame()
        line.setFrameShape(QFrame.VLine)
        line.setStyleSheet("color: #555;")
        tb_layout.addWidget(line)
        
        # Refresh Controls
        self.auto_cb = QCheckBox("Auto-Update")
        self.auto_cb.setChecked(False) # DEFAULT IS NOW OFF
        self.auto_cb.setStyleSheet("color: #ccc;")
        self.auto_cb.stateChanged.connect(self.toggle_auto)
        tb_layout.addWidget(self.auto_cb)
        
        self.ref_btn = QPushButton("⟳")
        self.ref_btn.setToolTip("Refresh Now")
        self.ref_btn.clicked.connect(self.trigger_refresh)
        self.ref_btn.setStyleSheet(btn_style)
        tb_layout.addWidget(self.ref_btn)
        
        right_layout.addWidget(toolbar)
        
        # 2. PROGRESS BAR (Hidden by default)
        self.progress = QProgressBar()
        self.progress.setFixedHeight(2)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet("QProgressBar { background: transparent; border: 0px; } QProgressBar::chunk { background-color: #2ecc71; }")
        self.progress.setRange(0, 0) # Indeterminate
        self.progress.hide()
        right_layout.addWidget(self.progress)
        
        # 3. WEB VIEW (Main Content)
        if PDF_IN_APP_SUPPORT:
            self.web_view = QWebEngineView()
            self.web_view.settings().setAttribute(QWebEngineSettings.PluginsEnabled, True)
            self.web_view.settings().setAttribute(QWebEngineSettings.PdfViewerEnabled, True)
            self.web_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            self.web_view.setStyleSheet("background-color: #2b2b2b;")
            right_layout.addWidget(self.web_view)
        else:
            err = QLabel("PyQtWebEngine Missing.\nRun: pip install PyQtWebEngine")
            err.setAlignment(Qt.AlignCenter)
            err.setStyleSheet("color: #e74c3c; font-size: 18px;")
            right_layout.addWidget(err)
            
        # 4. STATUS BAR (Bottom)
        self.status = QLabel("Ready")
        self.status.setStyleSheet("background-color: #252525; color: gray; padding: 2px 5px; font-size: 10px;")
        right_layout.addWidget(self.status)

        # Splitter setup
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        main_layout.addWidget(splitter)
        
        # Logic
        self.pdf_worker = PdfGeneratorWorker()
        self.pdf_worker.finished.connect(self.on_pdf_ready)
        self.is_refreshing = False
        
        # Start initial load ONCE (Auto-update is OFF by default)
        QTimer.singleShot(1000, self.trigger_refresh)

    def add_creator(self):
        w = TFFrameWidget()
        w.delete_requested.connect(self.remove_creator)
        self.tf_layout.addWidget(w)
        
    def remove_creator(self, widget):
        widget.stop()
        widget.deleteLater()
        
    def launch_tool(self, tool_name):
        try:
            # Force shell=True for reliable ROS command finding
            if tool_name == "rqt_graph":
                subprocess.Popen("rqt -s rqt_graph", shell=True)
            elif tool_name == "rqt_reconfigure":
                subprocess.Popen("ros2 run rqt_reconfigure rqt_reconfigure", shell=True)
        except Exception as e:
            print(f"Error launching {tool_name}: {e}")

    def trigger_refresh(self):
        if not self.is_refreshing:
            self.is_refreshing = True
            self.progress.show()
            self.ref_btn.setEnabled(False)
            self.status.setText("Listening for TF data (5s)...")
            self.pdf_worker.start()

    def on_pdf_ready(self, msg, path):
        self.is_refreshing = False
        self.progress.hide()
        self.ref_btn.setEnabled(True)
        
        t = datetime.now().strftime("%H:%M:%S")
        if "Error" not in msg and path and PDF_IN_APP_SUPPORT:
            self.status.setText(f"Last Updated: {t}")
            self.web_view.setUrl(QUrl.fromLocalFile(path))
        else:
            self.status.setText(f"Update Failed: {msg} ({t})")
            
        if self.auto_cb.isChecked():
            # Wait 2s then refresh again
            QTimer.singleShot(2000, self.trigger_refresh)

    def toggle_auto(self, state):
        if state == Qt.Checked and not self.is_refreshing:
            self.trigger_refresh()

    def closeEvent(self, event):
        cleanup_all_processes()
        event.accept()

if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QApplication(sys.argv)
    window = TFTreeWidget()
    window.show()
    sys.exit(app.exec_())

