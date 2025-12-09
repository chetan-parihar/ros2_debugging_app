# Utilities.py
from imports import *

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
        self.discovery_timer.start(2000)  # Refresh every 2 seconds
        
        # Initial population
        QTimer.singleShot(1000, self.refresh_ros_resources)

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
        self.max_size.setRange(0, 10000); self.max_size.setValue(0) # 0 means infinite usually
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
        
        # REMOVED: Open Terminal Button
        
        kill_btn = QPushButton("Kill Daemon")
        kill_btn.clicked.connect(self.cleanup_ros)
        debug_layout.addWidget(kill_btn)
        
        layout.addWidget(debug_group)
        layout.addStretch()
        return widget

    # --- LOGIC: Auto Discovery (OPTIMIZED) ---
    def refresh_ros_resources(self):
        """Fetches active topics and services from collector memory"""
        if not self.ros_collector:
            return

        # 1. Get Topics from Collector (Instant)
        topics = sorted(list(self.ros_collector.topics_info.keys()))
        
        # Update Completer
        model = QStringListModel(topics)
        self.topic_completer.setModel(model)

        # 2. Get Services
        try:
            current_srv = self.service_combo.currentText()
            service_names_types = self.ros_collector.get_service_names_and_types()
            services = sorted([name for name, _ in service_names_types])
            
            self.service_combo.clear()
            self.service_combo.addItems(services)
            
            # Restore selection
            idx = self.service_combo.findText(current_srv)
            if idx >= 0: self.service_combo.setCurrentIndex(idx)
        except Exception:
            pass

    # --- LOGIC: Bag Recording ---
    def start_recording(self):
            topics = self.record_topics.text().strip()
            bag_name = self.bag_name.text().strip()
            
            # --- NEW: Setup Save Location (Home/bag) ---
            # Get user's home directory (works on Linux/Windows/Mac)
            home_dir = os.path.expanduser("~")
            # Define the target folder path
            bag_folder = os.path.join(home_dir, "bag")
            
            # Create the folder if it doesn't exist
            if not os.path.exists(bag_folder):
                try:
                    os.makedirs(bag_folder)
                    print(f"Created folder: {bag_folder}")
                except OSError as e:
                    self.status_label.setText(f"❌ Error creating folder: {e}")
                    return
            # -------------------------------------------

            args = ['bag', 'record']
            if topics:
                args.extend(topics.split())
            else:
                args.append('-a') # Record All
                
            if bag_name:
                args.extend(['-o', bag_name])
                
            self.recording_process = QProcess()
            self.recording_process.setProgram('ros2')
            self.recording_process.setArguments(args)
            
            # --- NEW: Save directly into ~/bag ---
            self.recording_process.setWorkingDirectory(bag_folder)
            # -------------------------------------
            
            self.recording_process.started.connect(lambda: self.update_record_ui(True))
            self.recording_process.finished.connect(lambda: self.update_record_ui(False))
            self.recording_process.start()
            
    def stop_recording(self):
        if self.recording_process and self.recording_process.state() == QProcess.Running:
            import signal
            if sys.platform != 'win32':
                os.kill(self.recording_process.processId(), signal.SIGINT)
            else:
                self.recording_process.terminate()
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

    # --- LOGIC: Bag Playback ---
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
        data = self.playback_process.readAllStandardOutput().data().decode()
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
        
        if not srv: return

        cmd = ['ros2', 'service', 'call', srv]
        
        try:
            type_str = subprocess.check_output(['ros2', 'service', 'type', srv]).decode().strip()
            cmd.append(type_str)
            if req: cmd.append(req)
            
            self.status_label.setText(f"📞 Calling {srv} ({type_str})...")
            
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

    # --- LOGIC: Daemon ---
    def cleanup_ros(self):
        subprocess.run(['ros2', 'daemon', 'stop'])
        self.status_label.setText("✅ Daemon stopped (will restart automatically)")

    def closeEvent(self, event):
        self.discovery_timer.stop()
        if self.recording_process: self.stop_recording()
        if self.playback_process: self.stop_playback()
        event.accept()
