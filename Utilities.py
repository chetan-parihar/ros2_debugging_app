import sys
import os
import subprocess
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTabWidget, QGroupBox,
    QLineEdit, QSpinBox, QPushButton, QDoubleSpinBox, QTextEdit,
    QComboBox, QFileDialog, QMessageBox, QCompleter
)
from PyQt5.QtCore import Qt, QTimer, QProcess, QStringListModel

class UtilitiesWidget(QWidget):
    """Streamlined Utilities section with ROS bag and service tools"""

    def __init__(self, ros_collector=None):
        super().__init__()
        self.ros_collector = ros_collector
        
        # QProcess objects for better GUI integration
        self.recording_process = None
        self.playback_process = None
        
        self.setup_ui()
        
        # Timers for auto-discovery
        self.discovery_timer = QTimer()
        self.discovery_timer.timeout.connect(self.refresh_ros_resources)
        self.discovery_timer.start(5000)  # Refresh every 5 seconds
        
        # Initial population
        self.refresh_ros_resources()

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)

        # Title
        title_label = QLabel("🔧 ROS 2 Utilities - Bag Files & Services")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #4a9eff; margin-bottom: 10px;")
        layout.addWidget(title_label)

        # Tabs
        self.tabs = QTabWidget()
        self.bag_tab = self.create_bag_operations_tab()
        self.service_tab = self.create_service_tools_tab()
        self.tabs.addTab(self.bag_tab, "🎒 Bag Files")
        self.tabs.addTab(self.service_tab, "🛠️ Service Tools")
        layout.addWidget(self.tabs)
        
        # Status bar
        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet("color: #4a9eff; font-size: 11px; padding: 5px; background-color: #353535; border-radius: 3px;")
        layout.addWidget(self.status_label)

        self.setLayout(layout)

    def create_bag_operations_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # --- Recording Section ---
        record_group = QGroupBox("🎥 ROS Bag Recording")
        record_layout = QVBoxLayout(record_group)
        
        # Topic selection with Auto-Complete
        topic_layout = QHBoxLayout()
        topic_layout.addWidget(QLabel("Topics:"))
        self.record_topics = QLineEdit()
        self.record_topics.setPlaceholderText("Enter topics (space separated) or leave empty for ALL")
        self.topic_completer = QCompleter([]) 
        self.record_topics.setCompleter(self.topic_completer)
        topic_layout.addWidget(self.record_topics)
        record_layout.addLayout(topic_layout)
        
        # Options
        options_layout = QHBoxLayout()
        options_layout.addWidget(QLabel("Bag Name:"))
        self.bag_name = QLineEdit()
        self.bag_name.setPlaceholderText("my_recording_01")
        options_layout.addWidget(self.bag_name)
        
        options_layout.addWidget(QLabel("Max Size (MB):"))
        self.max_size = QSpinBox()
        self.max_size.setRange(10, 10000); self.max_size.setValue(0) # 0 means infinite usually, or handle logic
        options_layout.addWidget(self.max_size)
        record_layout.addLayout(options_layout)
        
        # Buttons
        btn_layout = QHBoxLayout()
        self.record_btn = QPushButton("⏺️ Start Rec")
        self.record_btn.setStyleSheet("background-color: #ff4444; color: white;")
        self.record_btn.clicked.connect(self.start_recording)
        
        self.stop_record_btn = QPushButton("⏹️ Stop")
        self.stop_record_btn.setEnabled(False)
        self.stop_record_btn.clicked.connect(self.stop_recording)
        
        btn_layout.addWidget(self.record_btn)
        btn_layout.addWidget(self.stop_record_btn)
        record_layout.addLayout(btn_layout)
        layout.addWidget(record_group)
        
        # --- Playback Section ---
        playback_group = QGroupBox("▶️ ROS Bag Playback")
        play_layout = QVBoxLayout(playback_group)
        
        file_layout = QHBoxLayout()
        self.bag_file = QLineEdit()
        self.bag_file.setPlaceholderText("Path to .mcap or .db3 file")
        browse_btn = QPushButton("📂")
        browse_btn.clicked.connect(self.browse_bag_file)
        file_layout.addWidget(self.bag_file)
        file_layout.addWidget(browse_btn)
        play_layout.addLayout(file_layout)
        
        play_opts = QHBoxLayout()
        play_opts.addWidget(QLabel("Rate:"))
        self.playback_rate = QDoubleSpinBox()
        self.playback_rate.setValue(1.0)
        play_opts.addWidget(self.playback_rate)
        
        self.play_btn = QPushButton("▶️ Play")
        self.play_btn.clicked.connect(self.play_bag)
        self.play_btn.setStyleSheet("background-color: #46cc71; color: white;")
        
        self.stop_play_btn = QPushButton("⏹️ Stop")
        self.stop_play_btn.setEnabled(False)
        self.stop_play_btn.clicked.connect(self.stop_playback)
        
        play_opts.addWidget(self.play_btn)
        play_opts.addWidget(self.stop_play_btn)
        play_layout.addLayout(play_opts)
        layout.addWidget(playback_group)

        # --- Info Section ---
        info_group = QGroupBox("📊 Bag Info")
        info_layout = QVBoxLayout(info_group)
        self.info_btn = QPushButton("🔍 Analyze Bag File")
        self.info_btn.clicked.connect(self.get_bag_info)
        info_layout.addWidget(self.info_btn)
        
        self.bag_info_display = QTextEdit()
        self.bag_info_display.setReadOnly(True)
        self.bag_info_display.setMaximumHeight(150)
        self.bag_info_display.setStyleSheet("font-family: monospace;")
        info_layout.addWidget(self.bag_info_display)
        layout.addWidget(info_group)
        
        return widget

    def create_service_tools_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Service Call
        srv_group = QGroupBox("📞 Service Caller")
        srv_layout = QVBoxLayout(srv_group)
        
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Service:"))
        self.service_combo = QComboBox()
        self.service_combo.setEditable(True) # Allow typing
        row1.addWidget(self.service_combo)
        
        self.refresh_srv_btn = QPushButton("🔄")
        self.refresh_srv_btn.setFixedWidth(30)
        self.refresh_srv_btn.clicked.connect(self.refresh_ros_resources)
        row1.addWidget(self.refresh_srv_btn)
        srv_layout.addLayout(row1)
        
        self.service_request = QTextEdit()
        self.service_request.setPlaceholderText('Arguments YAML/JSON: e.g. {data: true} or empty')
        self.service_request.setMaximumHeight(60)
        srv_layout.addWidget(self.service_request)
        
        self.call_service_btn = QPushButton("Call Service")
        self.call_service_btn.clicked.connect(self.call_service)
        srv_layout.addWidget(self.call_service_btn)
        
        self.service_response = QTextEdit()
        self.service_response.setReadOnly(True)
        self.service_response.setPlaceholderText("Response will appear here...")
        srv_layout.addWidget(self.service_response)
        
        layout.addWidget(srv_group)
        
        # Debug
        debug_group = QGroupBox("🐛 Debug Utils")
        debug_layout = QHBoxLayout(debug_group)
        
        term_btn = QPushButton("Open Terminal")
        term_btn.clicked.connect(self.open_ros2_cli)
        debug_layout.addWidget(term_btn)
        
        kill_btn = QPushButton("Kill Daemon")
        kill_btn.clicked.connect(self.cleanup_ros)
        debug_layout.addWidget(kill_btn)
        
        layout.addWidget(debug_group)
        layout.addStretch()
        return widget

    # --- LOGIC: Auto Discovery ---
    def refresh_ros_resources(self):
        """Fetches active topics and services to populate UI"""
        # 1. Get Topics
        try:
            # We use quick subprocess calls here as they are fast enough
            topics_out = subprocess.check_output(['ros2', 'topic', 'list'], timeout=1).decode()
            topics = [t for t in topics_out.split('\n') if t]
            
            # Update Completer for recording
            model = QStringListModel(topics)
            self.topic_completer.setModel(model)
        except:
            pass # ROS might not be running

        # 2. Get Services
        try:
            current_srv = self.service_combo.currentText()
            services_out = subprocess.check_output(['ros2', 'service', 'list'], timeout=1).decode()
            services = [s for s in services_out.split('\n') if s]
            
            self.service_combo.clear()
            self.service_combo.addItems(services)
            # Restore previous selection if it still exists
            idx = self.service_combo.findText(current_srv)
            if idx >= 0: self.service_combo.setCurrentIndex(idx)
        except:
            pass

    # --- LOGIC: Bag Recording (QProcess) ---
    def start_recording(self):
        topics = self.record_topics.text().strip()
        bag_name = self.bag_name.text().strip()
        
        args = ['bag', 'record']
        if topics:
            args.extend(topics.split())
        else:
            args.append('-a') # Record All
            
        if bag_name:
            args.extend(['-o', bag_name])
            
        # Using QProcess instead of subprocess for better control
        self.recording_process = QProcess()
        self.recording_process.setProgram('ros2')
        self.recording_process.setArguments(args)
        
        self.recording_process.started.connect(lambda: self.update_record_ui(True))
        self.recording_process.finished.connect(lambda: self.update_record_ui(False))
        self.recording_process.start()
        
    def stop_recording(self):
        if self.recording_process and self.recording_process.state() == QProcess.Running:
            # On Linux, sending SIGINT (Ctrl+C) to ROS bag is better than Kill
            # But QProcess.terminate() is usually SIGTERM. 
            # Ideally, we find the PID and send SIGINT.
            import signal
            os.kill(self.recording_process.processId(), signal.SIGINT)
            self.recording_process.waitForFinished(2000)

    def update_record_ui(self, is_recording):
        self.record_btn.setEnabled(not is_recording)
        self.stop_record_btn.setEnabled(is_recording)
        self.record_topics.setEnabled(not is_recording)
        if is_recording:
            self.status_label.setText("🎥 Recording active...")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
        else:
            self.status_label.setText("⏹️ Recording finished/stopped.")
            self.status_label.setStyleSheet("color: #4a9eff;")

    # --- LOGIC: Bag Playback (QProcess) ---
    def browse_bag_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Bag", "", "All Files (*)")
        if path: self.bag_file.setText(path)

    def play_bag(self):
        path = self.bag_file.text()
        if not os.path.exists(path):
            self.status_label.setText("❌ File not found")
            return

        self.playback_process = QProcess()
        self.playback_process.setProgram('ros2')
        self.playback_process.setArguments(['bag', 'play', path, '--rate', str(self.playback_rate.value())])
        
        self.playback_process.started.connect(lambda: self.update_play_ui(True))
        self.playback_process.finished.connect(lambda: self.update_play_ui(False))
        # Optional: Capture output to show progress
        self.playback_process.readyReadStandardOutput.connect(self.handle_play_output)
        
        self.playback_process.start()

    def stop_playback(self):
        if self.playback_process:
            self.playback_process.kill()

    def update_play_ui(self, is_playing):
        self.play_btn.setEnabled(not is_playing)
        self.stop_play_btn.setEnabled(is_playing)
        self.status_label.setText("▶️ Playing..." if is_playing else "⏹️ Playback stopped")

    def handle_play_output(self):
        # We can update status with current time from logs if needed
        data = self.playback_process.readAllStandardOutput().data().decode()
        # simplified logging to status
        if "time=" in data:
            self.status_label.setText(f"▶️ {data.strip()}")

    # --- LOGIC: Info ---
    def get_bag_info(self):
        path = self.bag_file.text()
        if not path: return
        
        try:
            res = subprocess.check_output(['ros2', 'bag', 'info', path]).decode()
            self.bag_info_display.setText(res)
        except Exception as e:
            self.bag_info_display.setText(f"Error reading bag: {e}")

    # --- LOGIC: Services ---
    def call_service(self):
        srv = self.service_combo.currentText()
        req = self.service_request.toPlainText().strip()
        
        cmd = ['ros2', 'service', 'call', srv]
        # We need to find the type first for a robust call, but usually CLI 
        # requires: ros2 service call /name type "{yaml}"
        # This simple version assumes the user knows what they are doing or we infer type
        
        # 1. Get Type
        try:
            type_str = subprocess.check_output(['ros2', 'service', 'type', srv]).decode().strip()
            cmd.append(type_str)
            if req: cmd.append(req)
            
            self.status_label.setText(f"📞 Calling {srv} ({type_str})...")
            
            # Run blocking for services (usually short)
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            out, err = process.communicate()
            
            if process.returncode == 0:
                self.service_response.setText(out.decode())
                self.status_label.setText("✅ Service Call Success")
            else:
                self.service_response.setText(f"Error:\n{err.decode()}")
                self.status_label.setText("❌ Service Call Failed")
                
        except Exception as e:
            self.service_response.setText(str(e))

    # --- LOGIC: Debug ---
    def open_ros2_cli(self):
        # Improved cross-platform terminal opener
        if sys.platform == 'win32':
            os.system('start cmd /k "echo ROS 2 CLI Environment"')
        else:
            # Try common linux terminals
            for term in ['gnome-terminal', 'konsole', 'xterm', 'terminator']:
                if os.path.exists(f"/usr/bin/{term}"):
                    subprocess.Popen([term])
                    return
            self.status_label.setText("❌ No compatible terminal found")

    def cleanup_ros(self):
        subprocess.run(['ros2', 'daemon', 'stop'])
        self.status_label.setText("✅ Daemon stopped")

    def closeEvent(self, event):
        self.discovery_timer.stop()
        if self.recording_process: self.stop_recording()
        if self.playback_process: self.stop_playback()
        event.accept()

# For testing independently
if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    w = UtilitiesWidget()
    w.show()
    sys.exit(app.exec_())









# # Utilities.py

# from imports import *
# import math
# import tempfile
# import subprocess
# import threading
# import time
# from collections import deque
# from datetime import datetime
# import yaml
# import json


# class UtilitiesWidget(QWidget):
#     """Streamlined Utilities section with ROS bag and service tools"""

#     def __init__(self, ros_collector=None):
#         super().__init__()
#         self.ros_collector = ros_collector
#         self.recording_process = None
#         self.bag_playback_process = None
#         self.setup_ui()

#     def setup_ui(self):
#         layout = QVBoxLayout()
#         layout.setContentsMargins(10, 10, 10, 10)
#         layout.setSpacing(15)

#         # Title
#         title_label = QLabel("🔧 ROS 2 Utilities - Bag Files & Services")
#         title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #4a9eff; margin-bottom: 10px;")
#         layout.addWidget(title_label)

#         # Create tab widget for different utility categories
#         self.tabs = QTabWidget()
        
#         # Tab 1: Bag File Operations
#         self.bag_tab = self.create_bag_operations_tab()
#         self.tabs.addTab(self.bag_tab, "🎒 Bag Files")
        
#         # Tab 2: Service Tools
#         self.service_tab = self.create_service_tools_tab()
#         self.tabs.addTab(self.service_tab, "🛠️ Service Tools")

#         layout.addWidget(self.tabs)
        
#         # Status bar
#         self.status_label = QLabel("Ready")
#         self.status_label.setStyleSheet("color: #4a9eff; font-size: 11px; padding: 5px; background-color: #353535; border-radius: 3px;")
#         layout.addWidget(self.status_label)

#         self.setLayout(layout)

#     def create_bag_operations_tab(self):
#         """Create bag file operations tab"""
#         widget = QWidget()
#         layout = QVBoxLayout(widget)
        
#         # Recording Section
#         record_group = QGroupBox("🎥 ROS Bag Recording")
#         record_layout = QVBoxLayout(record_group)
        
#         # Topic selection for recording
#         topic_layout = QHBoxLayout()
#         topic_layout.addWidget(QLabel("Topics to record:"))
#         self.record_topics = QLineEdit()
#         self.record_topics.setPlaceholderText("Enter topics (space separated) or leave empty for all topics")
#         self.record_topics.setMinimumHeight(35)
#         topic_layout.addWidget(self.record_topics)
#         record_layout.addLayout(topic_layout)
        
#         # Recording options
#         options_layout = QHBoxLayout()
        
#         options_layout.addWidget(QLabel("Bag name:"))
#         self.bag_name = QLineEdit()
#         self.bag_name.setPlaceholderText("recording_%Y%m%d_%H%M%S")
#         self.bag_name.setMinimumHeight(30)
#         options_layout.addWidget(self.bag_name)
        
#         options_layout.addWidget(QLabel("Max size (MB):"))
#         self.max_size = QSpinBox()
#         self.max_size.setRange(10, 10000)
#         self.max_size.setValue(100)
#         self.max_size.setMinimumHeight(30)
#         options_layout.addWidget(self.max_size)
        
#         options_layout.addStretch()
#         record_layout.addLayout(options_layout)
        
#         # Recording buttons
#         record_buttons = QHBoxLayout()
#         self.record_btn = QPushButton("⏺️ Start Recording")
#         self.record_btn.clicked.connect(self.start_recording)
#         self.record_btn.setMinimumHeight(40)
#         self.record_btn.setStyleSheet("background-color: #ff4444; color: white; font-weight: bold;")
#         record_buttons.addWidget(self.record_btn)
        
#         self.stop_record_btn = QPushButton("⏹️ Stop Recording")
#         self.stop_record_btn.clicked.connect(self.stop_recording)
#         self.stop_record_btn.setMinimumHeight(40)
#         self.stop_record_btn.setEnabled(False)
#         record_buttons.addWidget(self.stop_record_btn)
        
#         record_buttons.addStretch()
#         record_layout.addLayout(record_buttons)
        
#         layout.addWidget(record_group)
        
#         # Playback Section
#         playback_group = QGroupBox("▶️ ROS Bag Playback")
#         playback_layout = QVBoxLayout(playback_group)
        
#         # File selection
#         file_layout = QHBoxLayout()
#         file_layout.addWidget(QLabel("Bag file:"))
#         self.bag_file = QLineEdit()
#         self.bag_file.setMinimumHeight(35)
#         file_layout.addWidget(self.bag_file)
        
#         self.browse_btn = QPushButton("📁 Browse")
#         self.browse_btn.clicked.connect(self.browse_bag_file)
#         self.browse_btn.setMinimumHeight(35)
#         file_layout.addWidget(self.browse_btn)
#         playback_layout.addLayout(file_layout)
        
#         # Playback options
#         playback_options = QHBoxLayout()
        
#         playback_options.addWidget(QLabel("Rate:"))
#         self.playback_rate = QDoubleSpinBox()
#         self.playback_rate.setRange(0.1, 5.0)
#         self.playback_rate.setValue(1.0)
#         self.playback_rate.setSingleStep(0.1)
#         self.playback_rate.setMinimumHeight(30)
#         playback_options.addWidget(self.playback_rate)
        
#         playback_options.addWidget(QLabel("Start offset:"))
#         self.start_offset = QSpinBox()
#         self.start_offset.setRange(0, 3600)
#         self.start_offset.setValue(0)
#         self.start_offset.setSuffix(" sec")
#         self.start_offset.setMinimumHeight(30)
#         playback_options.addWidget(self.start_offset)
        
#         playback_options.addStretch()
#         playback_layout.addLayout(playback_options)
        
#         # Playback buttons
#         playback_buttons = QHBoxLayout()
#         self.play_btn = QPushButton("▶️ Play Bag")
#         self.play_btn.clicked.connect(self.play_bag)
#         self.play_btn.setMinimumHeight(40)
#         self.play_btn.setStyleSheet("background-color: #4a9eff; color: white; font-weight: bold;")
#         playback_buttons.addWidget(self.play_btn)
        
#         self.stop_play_btn = QPushButton("⏹️ Stop Playback")
#         self.stop_play_btn.clicked.connect(self.stop_playback)
#         self.stop_play_btn.setMinimumHeight(40)
#         self.stop_play_btn.setEnabled(False)
#         playback_buttons.addWidget(self.stop_play_btn)
        
#         playback_buttons.addStretch()
#         playback_layout.addLayout(playback_buttons)
        
#         layout.addWidget(playback_group)
        
#         # Bag Info Section
#         info_group = QGroupBox("📊 Bag File Information")
#         info_layout = QVBoxLayout(info_group)
        
#         info_buttons = QHBoxLayout()
#         self.info_btn = QPushButton("🔍 Get Bag Info")
#         self.info_btn.clicked.connect(self.get_bag_info)
#         self.info_btn.setMinimumHeight(35)
#         info_buttons.addWidget(self.info_btn)
        
#         self.export_btn = QPushButton("💾 Export to CSV")
#         self.export_btn.clicked.connect(self.export_bag_info)
#         self.export_btn.setMinimumHeight(35)
#         info_buttons.addWidget(self.export_btn)
        
#         info_buttons.addStretch()
#         info_layout.addLayout(info_buttons)
        
#         self.bag_info_display = QTextEdit()
#         self.bag_info_display.setMaximumHeight(150)
#         self.bag_info_display.setReadOnly(True)
#         info_layout.addWidget(self.bag_info_display)
        
#         layout.addWidget(info_group)
        
#         return widget

#     def create_service_tools_tab(self):
#         """Create service tools tab"""
#         widget = QWidget()
#         layout = QVBoxLayout(widget)
        
#         # ROS Service Tools
#         service_group = QGroupBox("🛠️ Service Tools")
#         service_layout = QVBoxLayout(service_group)
        
#         service_controls = QHBoxLayout()
#         service_controls.addWidget(QLabel("Service:"))
#         self.service_combo = QComboBox()
#         self.service_combo.setMinimumHeight(30)
#         service_controls.addWidget(self.service_combo)
        
#         self.call_service_btn = QPushButton("📞 Call Service")
#         self.call_service_btn.clicked.connect(self.call_service)
#         self.call_service_btn.setMinimumHeight(30)
#         service_controls.addWidget(self.call_service_btn)
        
#         service_controls.addStretch()
#         service_layout.addLayout(service_controls)
        
#         self.service_request = QTextEdit()
#         self.service_request.setMaximumHeight(80)
#         self.service_request.setPlaceholderText('Enter request JSON (e.g., {"data": "test"})')
#         service_layout.addWidget(self.service_request)
        
#         self.service_response = QTextEdit()
#         self.service_response.setMaximumHeight(100)
#         self.service_response.setReadOnly(True)
#         self.service_response.setPlaceholderText("Service response will appear here")
#         service_layout.addWidget(self.service_response)
        
#         layout.addWidget(service_group)
        
#         # Debug Tools
#         debug_group = QGroupBox("🐛 Debug Tools")
#         debug_layout = QVBoxLayout(debug_group)
        
#         debug_buttons = QHBoxLayout()
#         self.ros2_cli_btn = QPushButton("💻 ROS2 CLI Terminal")
#         self.ros2_cli_btn.clicked.connect(self.open_ros2_cli)
#         debug_buttons.addWidget(self.ros2_cli_btn)
        
#         self.deps_check_btn = QPushButton("🔍 Check Dependencies")
#         self.deps_check_btn.clicked.connect(self.check_dependencies)
#         debug_buttons.addWidget(self.deps_check_btn)
        
#         self.cleanup_btn = QPushButton("🧹 Cleanup ROS")
#         self.cleanup_btn.clicked.connect(self.cleanup_ros)
#         debug_buttons.addWidget(self.cleanup_btn)
        
#         debug_buttons.addStretch()
#         debug_layout.addLayout(debug_buttons)
        
#         layout.addWidget(debug_group)
        
#         return widget

#     # Bag File Operations Methods
#     def start_recording(self):
#         """Start ROS bag recording"""
#         try:
#             topics = self.record_topics.text().strip()
#             bag_name = self.bag_name.text().strip()
#             max_size = self.max_size.value()
            
#             cmd = ['ros2', 'bag', 'record']
            
#             if topics:
#                 cmd.extend(topics.split())
#             else:
#                 cmd.append('-a')  # Record all topics
            
#             if bag_name:
#                 cmd.extend(['-o', bag_name])
            
#             cmd.extend(['--max-bag-size', str(max_size)])
            
#             self.recording_process = subprocess.Popen(cmd)
#             self.record_btn.setEnabled(False)
#             self.stop_record_btn.setEnabled(True)
#             self.status_label.setText("🎥 Recording started...")
            
#         except Exception as e:
#             self.status_label.setText(f"❌ Recording error: {e}")

#     def stop_recording(self):
#         """Stop ROS bag recording"""
#         if self.recording_process:
#             self.recording_process.terminate()
#             self.recording_process.wait()
#             self.record_btn.setEnabled(True)
#             self.stop_record_btn.setEnabled(False)
#             self.status_label.setText("⏹️ Recording stopped")

#     def browse_bag_file(self):
#         """Browse for bag file"""
#         file_path, _ = QFileDialog.getOpenFileName(self, "Select ROS Bag File", "", "ROS Bag Files (*.db3)")
#         if file_path:
#             self.bag_file.setText(file_path)

#     def play_bag(self):
#         """Play ROS bag"""
#         try:
#             bag_file = self.bag_file.text().strip()
#             if not bag_file:
#                 self.status_label.setText("❌ Please select a bag file")
#                 return
            
#             rate = self.playback_rate.value()
#             offset = self.start_offset.value()
            
#             cmd = ['ros2', 'bag', 'play', bag_file, '--rate', str(rate)]
#             if offset > 0:
#                 cmd.extend(['--start-offset', str(offset)])
            
#             self.bag_playback_process = subprocess.Popen(cmd)
#             self.play_btn.setEnabled(False)
#             self.stop_play_btn.setEnabled(True)
#             self.status_label.setText("▶️ Playing bag file...")
            
#         except Exception as e:
#             self.status_label.setText(f"❌ Playback error: {e}")

#     def stop_playback(self):
#         """Stop bag playback"""
#         if self.bag_playback_process:
#             self.bag_playback_process.terminate()
#             self.bag_playback_process.wait()
#             self.play_btn.setEnabled(True)
#             self.stop_play_btn.setEnabled(False)
#             self.status_label.setText("⏹️ Playback stopped")

#     def get_bag_info(self):
#         """Get information about bag file"""
#         try:
#             bag_file = self.bag_file.text().strip()
#             if not bag_file:
#                 self.status_label.setText("❌ Please select a bag file")
#                 return
            
#             result = subprocess.run(['ros2', 'bag', 'info', bag_file], 
#                                   capture_output=True, text=True)
            
#             if result.returncode == 0:
#                 self.bag_info_display.setPlainText(result.stdout)
#                 self.status_label.setText("✅ Bag info retrieved")
#             else:
#                 self.bag_info_display.setPlainText(f"Error: {result.stderr}")
#                 self.status_label.setText("❌ Failed to get bag info")
                
#         except Exception as e:
#             self.status_label.setText(f"❌ Error: {e}")

#     def export_bag_info(self):
#         """Export bag info to CSV"""
#         try:
#             bag_file = self.bag_file.text().strip()
#             if not bag_file:
#                 self.status_label.setText("❌ Please select a bag file")
#                 return
            
#             # Get bag info and parse it
#             result = subprocess.run(['ros2', 'bag', 'info', bag_file], 
#                                   capture_output=True, text=True)
            
#             if result.returncode == 0:
#                 # Simple CSV conversion
#                 lines = result.stdout.split('\n')
#                 csv_data = "Parameter,Value\n"
#                 for line in lines:
#                     if ':' in line:
#                         key, value = line.split(':', 1)
#                         csv_data += f'"{key.strip()}","{value.strip()}"\n'
                
#                 # Save to file
#                 file_path, _ = QFileDialog.getSaveFileName(self, "Export Bag Info", "", "CSV Files (*.csv)")
#                 if file_path:
#                     with open(file_path, 'w') as f:
#                         f.write(csv_data)
#                     self.status_label.setText("✅ Bag info exported to CSV")
#             else:
#                 self.status_label.setText("❌ Failed to get bag info")
                
#         except Exception as e:
#             self.status_label.setText(f"❌ Export error: {e}")

#     # Service Tools Methods
#     def call_service(self):
#         """Call a ROS service"""
#         try:
#             service_name = self.service_combo.currentText().strip()
#             if not service_name:
#                 self.status_label.setText("❌ Please select a service")
#                 return
            
#             request_text = self.service_request.toPlainText().strip()
#             if not request_text:
#                 # Call service without arguments
#                 result = subprocess.run(['ros2', 'service', 'call', service_name], 
#                                       capture_output=True, text=True)
#             else:
#                 # Call service with JSON arguments
#                 result = subprocess.run(['ros2', 'service', 'call', service_name, request_text], 
#                                       capture_output=True, text=True)
            
#             if result.returncode == 0:
#                 self.service_response.setPlainText(result.stdout)
#                 self.status_label.setText(f"✅ Service {service_name} called successfully")
#             else:
#                 self.service_response.setPlainText(f"Error: {result.stderr}")
#                 self.status_label.setText("❌ Failed to call service")
                
#         except Exception as e:
#             self.status_label.setText(f"❌ Service call error: {e}")

#     def open_ros2_cli(self):
#         """Open ROS2 CLI terminal"""
#         try:
#             if sys.platform.startswith("linux"):
#                 subprocess.Popen(['gnome-terminal', '--', 'bash', '-c', 'ros2; exec bash'])
#             elif sys.platform.startswith("win"):
#                 subprocess.Popen(['cmd.exe', '/k', 'ros2'])
#             self.status_label.setText("✅ ROS2 CLI terminal opened")
#         except Exception as e:
#             self.status_label.setText(f"❌ Failed to open terminal: {e}")

#     def check_dependencies(self):
#         """Check ROS dependencies"""
#         try:
#             result = subprocess.run(['ros2', 'pkg', 'list'], capture_output=True, text=True)
#             if result.returncode == 0:
#                 packages = result.stdout.strip().split('\n')
#                 self.status_label.setText(f"✅ Found {len(packages)} ROS packages")
#             else:
#                 self.status_label.setText("❌ Failed to check dependencies")
#         except Exception as e:
#             self.status_label.setText(f"❌ Dependency check error: {e}")

#     def cleanup_ros(self):
#         """Cleanup ROS processes"""
#         try:
#             subprocess.run(['ros2', 'daemon', 'stop'], capture_output=True)
#             subprocess.run(['ros2', 'daemon', 'start'], capture_output=True)
#             self.status_label.setText("✅ ROS daemon restarted")
#         except Exception as e:
#             self.status_label.setText(f"❌ Cleanup error: {e}")

#     def closeEvent(self, event):
#         """Cleanup when widget is closed"""
#         if hasattr(self, 'monitor_timer'):
#             self.monitor_timer.stop()
#         if hasattr(self, 'populate_topics_timer'):
#             self.populate_topics_timer.stop()
#         if self.recording_process:
#             self.stop_recording()
#         if self.bag_playback_process:
#             self.stop_playback()
#         event.accept()