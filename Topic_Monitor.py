# Topic_Monitor.py

from imports import *


class TopicEchoThread(QThread):
    """Thread for topic echoing"""
    messageReceived = pyqtSignal(str)
    errorOccurred = pyqtSignal(str)
    finishedSignal = pyqtSignal(bool)  # True if finished normally, False if stopped
    
    def __init__(self, topic_name, echo_once=False):
        super().__init__()
        self.topic_name = topic_name
        self.echo_once = echo_once
        self.should_stop = False
        self.process = None
        
    def run(self):
        """Run the echo process using ros2 command line"""
        try:
            if self.echo_once:
                # Use --once flag for single message
                cmd = ['ros2', 'topic', 'echo', self.topic_name, '--once']
            else:
                # Continuous echo
                cmd = ['ros2', 'topic', 'echo', self.topic_name]
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            if self.echo_once:
                self.messageReceived.emit(f"[{timestamp}] 🎯 Echoing topic once: {self.topic_name}")
            else:
                self.messageReceived.emit(f"[{timestamp}] 🔄 Starting continuous echo for: {self.topic_name}")
            self.messageReceived.emit("-" * 50)
            
            # Start the process
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            if self.echo_once:
                # For single echo, wait for completion
                stdout, stderr = self.process.communicate(timeout=10)
                
                if self.process.returncode == 0:
                    if stdout.strip():
                        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                        self.messageReceived.emit(f"[{timestamp}] Message received:")
                        self.messageReceived.emit(stdout.strip())
                    else:
                        self.messageReceived.emit("No message content received")
                else:
                    if "Unknown topic" in stderr or "not found" in stderr:
                        self.errorOccurred.emit(f"Topic '{self.topic_name}' not found")
                    else:
                        self.errorOccurred.emit(f"Echo failed: {stderr.strip()}")
                self.finishedSignal.emit(True)
            else:
                # Continuous echo - read output until stopped
                while not self.should_stop and self.process.poll() is None:
                    line = self.process.stdout.readline()
                    if line:
                        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                        self.messageReceived.emit(f"[{timestamp}] {line.strip()}")
                    
                    # Small delay to prevent excessive CPU usage
                    time.sleep(0.01)
                
                # If we broke out due to stop signal, terminate the process
                if self.should_stop:
                    if self.process and self.process.poll() is None:
                        self.process.terminate()
                        try:
                            self.process.wait(timeout=1)
                        except subprocess.TimeoutExpired:
                            self.process.kill()
                    
                    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    self.messageReceived.emit(f"[{timestamp}] ⏹️ Echo stopped by user")
                    self.finishedSignal.emit(False)
                else:
                    # Process ended naturally
                    stdout, stderr = self.process.communicate()
                    if self.process.returncode != 0:
                        self.errorOccurred.emit(f"Echo process ended with error: {stderr.strip()}")
                    self.finishedSignal.emit(True)
                
        except subprocess.TimeoutExpired:
            self.errorOccurred.emit(f"Echo timed out - topic '{self.topic_name}' may not be publishing")
            self.finishedSignal.emit(True)
        except Exception as e:
            self.errorOccurred.emit(f"Echo failed: {str(e)}")
            self.finishedSignal.emit(True)
            
    def stop(self):
        """Stop the continuous echo"""
        self.should_stop = True


class TopicsMonitorWidget(QWidget):
    """Widget for monitoring ROS 2 topics"""
    
    def __init__(self, ros_collector):
        super().__init__()
        self.ros_collector = ros_collector
        self.echo_thread = None
        self.current_echo_topic = None
        self.is_echoing = False
        self.setup_ui()
        
        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_topics_display)
        self.update_timer.start(1000)
        
    def setup_ui(self):
        # Use a layout that supports resizing
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self.refresh_topics)
        controls_layout.addWidget(refresh_btn)
        
        controls_layout.addStretch()
        layout.addLayout(controls_layout)
        
        # Topics table - make it adjustable like Performance table
        topics_group = QGroupBox("📡 Topics Information")
        topics_layout = QVBoxLayout()
        
        self.topics_table = QTableWidget()
        self.topics_table.setColumnCount(6)
        self.topics_table.setHorizontalHeaderLabels([
            "Topic", "Type", "Publishers", "Subscribers", "Rate (Hz)", "Frame ID"
        ])
        
        # Make table adjustable and read-only like Performance table
        header = self.topics_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)  # Topic column stretches
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)

        self.topics_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.topics_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.topics_table.setEditTriggers(QAbstractItemView.NoEditTriggers)  # Read-only like Performance table
        
        # Connect signals
        self.topics_table.doubleClicked.connect(self.on_topic_double_clicked)
        self.topics_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.topics_table.customContextMenuRequested.connect(self.show_context_menu)
        self.topics_table.itemSelectionChanged.connect(self.on_topic_selected)
        
        topics_layout.addWidget(self.topics_table)
        topics_group.setLayout(topics_layout)
        layout.addWidget(topics_group)
        
        # Echo controls
        echo_group = QGroupBox("🔊 Topic Echo")
        echo_layout = QVBoxLayout()
        
        echo_controls = QHBoxLayout()
        
        # Echo button
        self.echo_btn = QPushButton("▶️ Start Continuous Echo")
        self.echo_btn.clicked.connect(self.toggle_echo)
        self.echo_btn.setToolTip("Start/stop continuous echo from the selected topic")
        echo_controls.addWidget(self.echo_btn)
        
        self.echo_topic_label = QLabel("No topic selected")
        self.echo_topic_label.setStyleSheet("color: #4a9eff; font-weight: bold;")
        echo_controls.addWidget(self.echo_topic_label)
        
        echo_controls.addStretch()
        
        # Add clear button for echo output
        clear_echo_btn = QPushButton("🗑️ Clear Output")
        clear_echo_btn.clicked.connect(self.clear_echo_output)
        echo_controls.addWidget(clear_echo_btn)
        
        echo_layout.addLayout(echo_controls)
        
        # Echo output - make it resizable
        self.echo_output = QTextEdit()
        self.echo_output.setMinimumHeight(150)
        self.echo_output.setMaximumHeight(400)
        self.echo_output.setFont(QFont("Courier", 9))
        self.echo_output.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        echo_layout.addWidget(self.echo_output)
        
        echo_group.setLayout(echo_layout)
        layout.addWidget(echo_group)
        
        # Set stretch factors to control resizing behavior
        layout.setStretchFactor(topics_group, 3)  # Table gets 3 parts of space
        layout.setStretchFactor(echo_group, 1)    # Echo gets 1 part of space
        
        self.setLayout(layout)
        
        # Initialize echo state
        self.update_echo_button()
        
    def show_context_menu(self, position):
        """Show right-click context menu for copying topic name"""
        try:
            menu = QMenu(self)
            copy_action = menu.addAction("📋 Copy Topic Name")
            
            # Get the row at the right-click position
            row = self.topics_table.rowAt(position.y())
            if row < 0 or row >= self.topics_table.rowCount():
                return
                
            action = menu.exec_(self.topics_table.mapToGlobal(position))
            
            if action == copy_action:
                # Get the topic name from the first column of the selected row
                topic_name_item = self.topics_table.item(row, 0)
                if topic_name_item:
                    topic_name = topic_name_item.text()
                    QApplication.clipboard().setText(topic_name)
                    
                    # Show brief feedback
                    QToolTip.showText(QCursor.pos(), f"Copied: {topic_name}", self, QRect(), 2000)
        except Exception as e:
            print(f"Error in context menu: {e}")
        
    def on_topic_selected(self):
        """Handle topic selection change - single click"""
        selected_items = self.topics_table.selectedItems()
        if selected_items:
            row = selected_items[0].row()
            topic_name_item = self.topics_table.item(row, 0)
            if topic_name_item:
                topic_name = topic_name_item.text()
                
                # Only update selection if we're not currently echoing
                if not self.is_echoing:
                    self.set_echo_topic(topic_name)
                else:
                    # If echoing, just update the label but don't change current topic
                    self.echo_topic_label.setText(f"Selected: {topic_name} (Echoing: {self.current_echo_topic})")
        
    def on_topic_double_clicked(self, index):
        """Handle double-click on topic - echo once or get frame_id"""
        current_row = index.row()
        current_col = index.column()
        
        if current_row >= 0:
            topic_name = self.topics_table.item(current_row, 0).text()
            
            if current_col == 5:  # Frame ID column
                # Get frame_id on demand
                frame_id = self.get_frame_id_for_topic(topic_name)
                self.topics_table.setItem(current_row, 5, QTableWidgetItem(frame_id))
            else:
                # Set selected topic and echo once immediately
                self.set_echo_topic(topic_name)
                self.echo_selected_topic_once()
        
    def refresh_topics(self):
        """Refresh topics list"""
        self.ros_collector.update_topics_info()
        self.update_topics_display()
        
    def update_topics_display(self):
        """Update the topics display table"""
        topics_info = self.ros_collector.topics_info
        
        self.topics_table.setRowCount(len(topics_info))
        
        for row, (topic_name, info) in enumerate(topics_info.items()):
            self.topics_table.setItem(row, 0, QTableWidgetItem(topic_name))
            self.topics_table.setItem(row, 1, QTableWidgetItem(info['type']))
            self.topics_table.setItem(row, 2, QTableWidgetItem(str(info['publishers'])))
            self.topics_table.setItem(row, 3, QTableWidgetItem(str(info['subscribers'])))
            self.topics_table.setItem(row, 4, QTableWidgetItem(f"{info['rate']:.1f}"))
            self.topics_table.setItem(row, 5, QTableWidgetItem(info.get('frame_id', 'Double click here')))
            
    def get_frame_id_for_topic(self, topic_name):
        """Get frame_id for a specific topic on demand"""
        try:
            frame_id = self.ros_collector.get_topic_frame_id(topic_name)
            # Update the topic info with the frame_id
            if topic_name in self.ros_collector.topics_info:
                self.ros_collector.topics_info[topic_name]['frame_id'] = frame_id
            return frame_id
        except Exception as e:
            return "Error getting frame_id"
            
    def set_echo_topic(self, topic_name):
        """Set the topic for echo"""
        self.current_echo_topic = topic_name
        self.echo_topic_label.setText(f"Selected: {topic_name}")
        self.update_echo_button()
        
    def update_echo_button(self):
        """Update echo button state based on selection and echo status"""
        has_topic = self.current_echo_topic is not None
        
        if self.is_echoing:
            self.echo_btn.setText("⏹️ Stop Continuous Echo")
            self.echo_btn.setStyleSheet("background-color: #ff4444; color: white;")
            self.echo_btn.setEnabled(True)
        else:
            self.echo_btn.setText("▶️ Start Continuous Echo")
            self.echo_btn.setStyleSheet("")
            self.echo_btn.setEnabled(has_topic)
            
    def echo_selected_topic_once(self):
        """Echo one message from the selected topic"""
        if not self.current_echo_topic:
            return
            
        # Don't interfere if continuous echo is running
        if self.is_echoing:
            QMessageBox.information(self, "Info", "Please stop continuous echo first before using echo once")
            return
            
        topic_name = self.current_echo_topic
        
        # Clear previous output
        self.echo_output.clear()
        
        # Create and start echo thread for single message
        self.echo_thread = TopicEchoThread(topic_name, echo_once=True)
        self.echo_thread.messageReceived.connect(self.display_echo_message)
        self.echo_thread.errorOccurred.connect(self.display_echo_error)
        self.echo_thread.finishedSignal.connect(self.echo_finished)
        
        self.echo_thread.start()
            
    def toggle_echo(self):
        """Toggle continuous echo on/off"""
        if not self.current_echo_topic:
            QMessageBox.warning(self, "Warning", "Please select a topic first by clicking on it")
            return
            
        if self.is_echoing:
            self.stop_echo()
        else:
            self.start_continuous_echo()
            
    def start_continuous_echo(self):
        """Start continuous echo"""
        if not self.current_echo_topic:
            return
            
        topic_name = self.current_echo_topic
        
        # Clear previous output
        self.echo_output.clear()
        
        # Create and start echo thread for continuous echo
        self.echo_thread = TopicEchoThread(topic_name, echo_once=False)
        self.echo_thread.messageReceived.connect(self.display_echo_message)
        self.echo_thread.errorOccurred.connect(self.display_echo_error)
        self.echo_thread.finishedSignal.connect(self.echo_finished)
        
        self.is_echoing = True
        self.echo_thread.start()
        self.update_echo_button()
        
    def stop_echo(self):
        """Stop continuous echo"""
        if self.echo_thread and self.echo_thread.isRunning():
            # Use a timer to avoid blocking the UI
            QTimer.singleShot(100, self.safe_stop_echo)
        
    def safe_stop_echo(self):
        """Safely stop the echo thread without blocking"""
        if self.echo_thread and self.echo_thread.isRunning():
            self.echo_thread.stop()
            # Don't wait here - let the finished signal handle cleanup
        
    def clear_echo_output(self):
        """Clear the echo output area"""
        self.echo_output.clear()
        
    def echo_finished(self, normal_exit=True):
        """Handle echo completion"""
        self.is_echoing = False
        self.echo_thread = None
        self.update_echo_button()
            
    def display_echo_message(self, message: str):
        """Display echo message in the output area"""
        self.echo_output.append(message)
        # Scroll to bottom
        cursor = self.echo_output.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.echo_output.setTextCursor(cursor)
        
    def display_echo_error(self, error: str):
        """Display echo error"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        self.echo_output.append(f"[{timestamp}] ❌ {error}")