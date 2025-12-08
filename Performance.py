# Performance.py
from imports import *

class PerformanceWidget(QWidget):
    """Widget for CPU monitoring and logging"""
    
    def __init__(self, ros_collector):
        super().__init__()
        self.ros_collector = ros_collector
        self.setup_ui()
        
        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_display)
        self.update_timer.start(2000)
        
        # Track start time
        self.start_time = time.time()
        
        # CPU monitoring data
        self.node_cpu_usage = {}
        self.topic_cpu_usage = {}
        self.process_cpu_data = {}
        
    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # CPU Usage by Nodes section
        nodes_cpu_group = QGroupBox("🖥️ CPU Usage by Nodes")
        nodes_cpu_layout = QVBoxLayout()
        
        # Node CPU table
        self.nodes_cpu_table = QTableWidget()
        self.nodes_cpu_table.setColumnCount(4)
        self.nodes_cpu_table.setHorizontalHeaderLabels([
            "Node Name", "CPU %", "Memory MB", "Process ID"
        ])
        
        # Configure table
        nodes_header = self.nodes_cpu_table.horizontalHeader()
        nodes_header.setSectionResizeMode(0, QHeaderView.Stretch)
        for i in range(1, 4):
            nodes_header.setSectionResizeMode(i, QHeaderView.ResizeToContents)
        
        self.nodes_cpu_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.nodes_cpu_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.nodes_cpu_table.setAlternatingRowColors(True)
        self.nodes_cpu_table.setSortingEnabled(True)
        self.nodes_cpu_table.setMinimumHeight(200)
        
        nodes_cpu_layout.addWidget(self.nodes_cpu_table)
        nodes_cpu_group.setLayout(nodes_cpu_layout)
        layout.addWidget(nodes_cpu_group)
        
        # CPU Usage by Topics section
        topics_cpu_group = QGroupBox("📡 CPU Usage by Topics")
        topics_cpu_layout = QVBoxLayout()
        
        # Topic CPU table
        self.topics_cpu_table = QTableWidget()
        self.topics_cpu_table.setColumnCount(5)
        self.topics_cpu_table.setHorizontalHeaderLabels([
            "Topic Name", "Type", "Rate (Hz)", "CPU Impact %", "Bandwidth"
        ])
        
        # Configure table
        topics_header = self.topics_cpu_table.horizontalHeader()
        topics_header.setSectionResizeMode(0, QHeaderView.Stretch)
        for i in range(1, 5):
            topics_header.setSectionResizeMode(i, QHeaderView.ResizeToContents)
        
        self.topics_cpu_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.topics_cpu_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.topics_cpu_table.setAlternatingRowColors(True)
        self.topics_cpu_table.setSortingEnabled(True)
        self.topics_cpu_table.setMinimumHeight(200)
        
        topics_cpu_layout.addWidget(self.topics_cpu_table)
        topics_cpu_group.setLayout(topics_cpu_layout)
        layout.addWidget(topics_cpu_group)
        
        # Logging console
        log_group = QGroupBox("📝 System Logs & Alerts")
        log_layout = QVBoxLayout()
        
        # Log controls
        log_controls = QHBoxLayout()
        log_controls.addWidget(QLabel("Filter Level:"))
        
        self.log_level = QComboBox()
        self.log_level.addItems(["ALL", "DEBUG", "INFO", "WARN", "ERROR", "FATAL"])
        self.log_level.setCurrentText("INFO")
        self.log_level.currentTextChanged.connect(self.filter_logs)
        log_controls.addWidget(self.log_level)
        
        # Log search
        log_controls.addWidget(QLabel("Search:"))
        self.log_search = QLineEdit()
        self.log_search.setPlaceholderText("Search logs...")
        self.log_search.textChanged.connect(self.filter_logs)
        log_controls.addWidget(self.log_search)
        
        clear_btn = QPushButton("🗑️ Clear")
        clear_btn.clicked.connect(self.clear_logs)
        log_controls.addWidget(clear_btn)
        
        export_btn = QPushButton("💾 Export")
        export_btn.clicked.connect(self.export_logs)
        log_controls.addWidget(export_btn)
        
        auto_scroll_cb = QCheckBox("Auto-scroll")
        auto_scroll_cb.setChecked(True)
        self.auto_scroll = True
        auto_scroll_cb.toggled.connect(self.toggle_auto_scroll)
        log_controls.addWidget(auto_scroll_cb)
        
        log_controls.addStretch()
        log_layout.addLayout(log_controls)
        
        # Log display
        self.log_display = QTextEdit()
        self.log_display.setFont(QFont("Courier", 9))
        self.log_display.setMinimumHeight(200)
        self.log_display.setReadOnly(True)
        
        # Add context menu for log display
        self.log_display.setContextMenuPolicy(Qt.CustomContextMenu)
        self.log_display.customContextMenuRequested.connect(self.show_log_context_menu)
        
        log_layout.addWidget(self.log_display)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        self.setLayout(layout)
        
    def update_cpu_usage_data(self):
        """Update CPU usage data for nodes and topics"""
        try:
            # Clear previous data
            self.node_cpu_usage.clear()
            self.topic_cpu_usage.clear()
            self.process_cpu_data.clear()
            
            # Get all processes and filter ROS 2 related ones
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info', 'status', 'cmdline']):
                try:
                    process_name = proc.info['name'].lower()
                    cmdline = proc.info['cmdline'] or []
                    
                    # Filter ROS 2 processes
                    is_ros_process = any(ros_indicator in process_name for ros_indicator in 
                                       ['ros', 'rcl', 'node', 'launch', 'tf', 'slam', 'nav'])
                    
                    # Also check command line for node names
                    cmdline_str = ' '.join(cmdline)
                    is_ros_process = is_ros_process or any(term in cmdline_str for term in 
                                                         ['ros2', 'node', 'launch', 'package'])
                    
                    if is_ros_process:
                        cpu_percent = proc.info['cpu_percent'] or 0
                        memory_mb = (proc.info['memory_info'].rss / 1024 / 1024) if proc.info['memory_info'] else 0
                        
                        # Store process data
                        self.process_cpu_data[proc.info['pid']] = {
                            'name': proc.info['name'],
                            'cpu': cpu_percent,
                            'memory': memory_mb,
                            'cmdline': cmdline_str
                        }
                        
                        # Try to extract node name from command line
                        node_name = self.extract_node_name(cmdline_str, proc.info['name'])
                        
                        if node_name:
                            if node_name not in self.node_cpu_usage:
                                self.node_cpu_usage[node_name] = {
                                    'cpu': 0,
                                    'memory': 0,
                                    'pids': []
                                }
                            
                            self.node_cpu_usage[node_name]['cpu'] += cpu_percent
                            self.node_cpu_usage[node_name]['memory'] += memory_mb
                            self.node_cpu_usage[node_name]['pids'].append(proc.info['pid'])
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Estimate topic CPU impact based on message rates and sizes
            self.estimate_topic_cpu_impact()
            
        except Exception as e:
            self.add_log_entry("ERROR", f"CPU monitoring error: {e}")
    
    def extract_node_name(self, cmdline, process_name):
        """Extract node name from command line arguments"""
        try:
            # Look for common ROS 2 node patterns
            patterns = [
                r'--ros-args\s+-r\s+__node:=([^\s]+)',
                r'__node:=([^\s]+)',
                r'--node-name\s+([^\s]+)',
                r'/([^/\s]+)\s+__node',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, cmdline)
                if match:
                    return match.group(1)
            
            # Fallback: use process name
            return process_name
            
        except Exception:
            return process_name
    
    def estimate_topic_cpu_impact(self):
        """Estimate CPU impact of topics based on message rates and sizes"""
        try:
            topics_info = self.ros_collector.topics_info
            
            for topic_name, info in topics_info.items():
                if 'parameter_events' in topic_name or 'rosout' in topic_name:
                    continue
                
                # Estimate CPU impact based on message rate and complexity
                base_cpu = info['rate'] * 0.01  # Base CPU per message
                
                # Adjust for message type complexity
                type_complexity = 1.0
                if 'Image' in info['type']:
                    type_complexity = 5.0
                elif 'PointCloud' in info['type']:
                    type_complexity = 3.0
                elif 'LaserScan' in info['type']:
                    type_complexity = 2.0
                
                # Adjust for number of subscribers
                subscriber_factor = 1 + (info['subscribers'] * 0.1)
                
                estimated_cpu = base_cpu * type_complexity * subscriber_factor
                
                self.topic_cpu_usage[topic_name] = {
                    'cpu': estimated_cpu,
                    'rate': info['rate'],
                    'type': info['type'],
                    'bandwidth': info['bandwidth']
                }
                
        except Exception as e:
            self.add_log_entry("ERROR", f"Topic CPU estimation error: {e}")
    
    def update_nodes_cpu_table(self):
        """Update the nodes CPU usage table"""
        try:
            # Sort nodes by CPU usage (descending)
            sorted_nodes = sorted(self.node_cpu_usage.items(), 
                                key=lambda x: x[1]['cpu'], reverse=True)
            
            self.nodes_cpu_table.setRowCount(len(sorted_nodes))
            
            for row, (node_name, data) in enumerate(sorted_nodes):
                # Node name
                name_item = QTableWidgetItem(node_name)
                
                # CPU usage with color coding
                cpu_item = QTableWidgetItem(f"{data['cpu']:.1f}%")
                if data['cpu'] > 20.0:
                    cpu_item.setBackground(QColor(255, 107, 74, 80))  # Red for high CPU
                elif data['cpu'] > 10.0:
                    cpu_item.setBackground(QColor(255, 206, 84, 60))  # Yellow for medium CPU
                
                # Memory usage
                memory_item = QTableWidgetItem(f"{data['memory']:.1f} MB")
                
                # Process IDs
                pids_item = QTableWidgetItem(", ".join(map(str, data['pids'])))
                
                self.nodes_cpu_table.setItem(row, 0, name_item)
                self.nodes_cpu_table.setItem(row, 1, cpu_item)
                self.nodes_cpu_table.setItem(row, 2, memory_item)
                self.nodes_cpu_table.setItem(row, 3, pids_item)
                
        except Exception as e:
            self.add_log_entry("ERROR", f"Nodes CPU table update error: {e}")
    
    def update_topics_cpu_table(self):
        """Update the topics CPU usage table"""
        try:
            # Sort topics by CPU impact (descending)
            sorted_topics = sorted(self.topic_cpu_usage.items(), 
                                 key=lambda x: x[1]['cpu'], reverse=True)
            
            self.topics_cpu_table.setRowCount(len(sorted_topics))
            
            for row, (topic_name, data) in enumerate(sorted_topics):
                # Topic name
                name_item = QTableWidgetItem(topic_name)
                
                # Type
                type_item = QTableWidgetItem(data['type'])
                
                # Rate
                rate_item = QTableWidgetItem(f"{data['rate']:.1f} Hz")
                
                # CPU impact with color coding
                cpu_item = QTableWidgetItem(f"{data['cpu']:.2f}%")
                if data['cpu'] > 1.0:
                    cpu_item.setBackground(QColor(255, 107, 74, 80))
                elif data['cpu'] > 0.5:
                    cpu_item.setBackground(QColor(255, 206, 84, 60))
                
                # Bandwidth
                bw_item = QTableWidgetItem(data['bandwidth'])
                
                self.topics_cpu_table.setItem(row, 0, name_item)
                self.topics_cpu_table.setItem(row, 1, type_item)
                self.topics_cpu_table.setItem(row, 2, rate_item)
                self.topics_cpu_table.setItem(row, 3, cpu_item)
                self.topics_cpu_table.setItem(row, 4, bw_item)
                
        except Exception as e:
            self.add_log_entry("ERROR", f"Topics CPU table update error: {e}")
    
    def show_log_context_menu(self, position):
        """Context menu for log display"""
        menu = QMenu(self)
        
        copy_action = menu.addAction("📋 Copy Selected Text")
        select_all_action = menu.addAction("📋 Select All")
        clear_action = menu.addAction("🗑️ Clear Logs")
        menu.addSeparator()
        find_action = menu.addAction("🔍 Find in Logs")
        
        action = menu.exec_(self.log_display.mapToGlobal(position))
        
        if action == copy_action:
            self.log_display.copy()
        elif action == select_all_action:
            self.log_display.selectAll()
        elif action == clear_action:
            self.clear_logs()
        elif action == find_action:
            self.find_in_logs()
    
    def find_in_logs(self):
        """Find text in logs"""
        text, ok = QInputDialog.getText(self, "Find in Logs", "Search text:")
        if ok and text:
            # Simple search implementation
            found = self.log_display.find(text)
            if not found:
                self.show_tooltip(f"Text '{text}' not found")
    
    def show_tooltip(self, message):
        """Show temporary tooltip"""
        QToolTip.showText(QCursor.pos(), message, self, QRect(), 2000)
    
    def add_log_entry(self, level, message):
        """Add entry to logs"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] [{level}] {message}"
        
        if hasattr(self.ros_collector, 'system_logs'):
            self.ros_collector.system_logs.append(log_entry)
    
    def update_display(self):
        """Update CPU monitoring and logs"""
        self.update_cpu_usage_data()
        self.update_nodes_cpu_table()
        self.update_topics_cpu_table()
        self.update_logs()
        
    def update_logs(self):
        """Update the log display"""
        try:
            if hasattr(self.ros_collector, 'system_logs'):
                # Get filter settings
                level_filter = self.log_level.currentText()
                search_text = self.log_search.text().lower()
                
                # Clear current display
                self.log_display.clear()
                
                # Filter and display logs
                filtered_logs = []
                for log in self.ros_collector.system_logs:
                    # Apply level filter
                    if level_filter != "ALL" and f"[{level_filter}]" not in log:
                        continue
                    
                    # Apply search filter
                    if search_text and search_text not in log.lower():
                        continue
                    
                    filtered_logs.append(log)
                
                # Add filtered logs to display with formatting
                for log in filtered_logs[-1000:]:  # Limit to last 1000 entries
                    self.log_display.append(log)
                
                # Auto-scroll to bottom if enabled
                if self.auto_scroll:
                    self.log_display.verticalScrollBar().setValue(
                        self.log_display.verticalScrollBar().maximum()
                    )
                    
        except Exception as e:
            print(f"Log update error: {e}")
    
    def filter_logs(self):
        """Apply filters to log display"""
        self.update_logs()
    
    def clear_logs(self):
        """Clear all logs"""
        if hasattr(self.ros_collector, 'system_logs'):
            self.ros_collector.system_logs.clear()
        self.log_display.clear()
        self.add_log_entry("INFO", "Logs cleared")
    
    def export_logs(self):
        """Export logs to file"""
        try:
            filename, _ = QFileDialog.getSaveFileName(
                self, "Export Logs", "ros2_debug_logs.txt", "Text Files (*.txt)"
            )
            
            if filename:
                with open(filename, 'w') as f:
                    if hasattr(self.ros_collector, 'system_logs'):
                        for log in self.ros_collector.system_logs:
                            f.write(log + '\n')
                
                self.add_log_entry("INFO", f"Logs exported to {filename}")
                
        except Exception as e:
            self.add_log_entry("ERROR", f"Export error: {e}")
    
    def toggle_auto_scroll(self, enabled):
        """Toggle auto-scroll for logs"""
        self.auto_scroll = enabled



        