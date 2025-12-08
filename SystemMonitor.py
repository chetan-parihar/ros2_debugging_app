# SystemMonitor.py
from imports import *
from collections import deque

class SystemMonitorWidget(QWidget):
    """Advanced system monitoring with hardware-specific metrics"""
    
    def __init__(self, ros_collector):
        super().__init__()
        self.ros_collector = ros_collector
        self.setup_ui()
        
        # Monitoring timers
        self.system_timer = QTimer()
        self.system_timer.timeout.connect(self.update_system_metrics)
        self.system_timer.start(3000)
        
        # Historical data for trends
        self.cpu_history = deque(maxlen=60)
        self.memory_history = deque(maxlen=60)
        self.power_history = deque(maxlen=60)
        self.disk_history = deque(maxlen=60)
        self.network_history = deque(maxlen=60)
        
        # Previous values for rate calculation
        self.prev_disk_io = None
        self.prev_net_io = None
        self.prev_time = time.time()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # Hardware Monitoring
        hw_group = QGroupBox("🖥️ Hardware Monitoring")
        hw_layout = QGridLayout()
        
        # CPU Monitoring
        hw_layout.addWidget(QLabel("CPU Usage:"), 0, 0)
        self.cpu_usage = QProgressBar()
        self.cpu_usage.setMaximum(100)
        self.cpu_usage.setStyleSheet("QProgressBar::chunk { background-color: #4a9eff; }")
        hw_layout.addWidget(self.cpu_usage, 0, 1)
        
        self.cpu_freq = QLabel("Frequency: N/A")
        self.cpu_freq.setStyleSheet("color: #cccccc;")
        hw_layout.addWidget(self.cpu_freq, 0, 2)
        
        self.cpu_temp = QLabel("Temperature: N/A")
        self.cpu_temp.setStyleSheet("color: #cccccc;")
        hw_layout.addWidget(self.cpu_temp, 0, 3)
        
        self.cpu_cores = QLabel("Cores: N/A")
        self.cpu_cores.setStyleSheet("color: #cccccc;")
        hw_layout.addWidget(self.cpu_cores, 0, 4)
        
        # Memory Monitoring
        hw_layout.addWidget(QLabel("Memory Usage:"), 1, 0)
        self.memory_usage = QProgressBar()
        self.memory_usage.setMaximum(100)
        self.memory_usage.setStyleSheet("QProgressBar::chunk { background-color: #ff6b4a; }")
        hw_layout.addWidget(self.memory_usage, 1, 1)
        
        self.memory_total = QLabel("Total: N/A")
        self.memory_total.setStyleSheet("color: #cccccc;")
        hw_layout.addWidget(self.memory_total, 1, 2)
        
        self.memory_available = QLabel("Available: N/A")
        self.memory_available.setStyleSheet("color: #cccccc;")
        hw_layout.addWidget(self.memory_available, 1, 3)
        
        self.memory_used = QLabel("Used: N/A")
        self.memory_used.setStyleSheet("color: #cccccc;")
        hw_layout.addWidget(self.memory_used, 1, 4)
        
        # Disk I/O
        hw_layout.addWidget(QLabel("Disk I/O:"), 2, 0)
        self.disk_read = QLabel("Read: 0 MB/s")
        self.disk_read.setStyleSheet("color: #2ecc71;")
        hw_layout.addWidget(self.disk_read, 2, 1)
        
        self.disk_write = QLabel("Write: 0 MB/s")
        self.disk_write.setStyleSheet("color: #e74c3c;")
        hw_layout.addWidget(self.disk_write, 2, 2)
        
        self.disk_usage = QLabel("Usage: N/A")
        self.disk_usage.setStyleSheet("color: #cccccc;")
        hw_layout.addWidget(self.disk_usage, 2, 3)
        
        # Network
        hw_layout.addWidget(QLabel("Network:"), 3, 0)
        self.network_up = QLabel("Upload: 0 KB/s")
        self.network_up.setStyleSheet("color: #3498db;")
        hw_layout.addWidget(self.network_up, 3, 1)
        
        self.network_down = QLabel("Download: 0 KB/s")
        self.network_down.setStyleSheet("color: #9b59b6;")
        hw_layout.addWidget(self.network_down, 3, 2)
        
        self.network_connections = QLabel("Connections: 0")
        self.network_connections.setStyleSheet("color: #cccccc;")
        hw_layout.addWidget(self.network_connections, 3, 3)
        
        hw_group.setLayout(hw_layout)
        layout.addWidget(hw_group)
        
        # ROS 2 Specific Resource Usage
        ros_group = QGroupBox("🚀 ROS 2 Resource Analysis")
        ros_layout = QVBoxLayout()
        
        # Controls
        ros_controls = QHBoxLayout()
        ros_controls.addWidget(QLabel("Sort by:"))
        
        self.ros_sort_combo = QComboBox()
        self.ros_sort_combo.addItems(["Power", "CPU", "Memory", "Name"])
        self.ros_sort_combo.currentTextChanged.connect(self.update_ros_resources)
        ros_controls.addWidget(self.ros_sort_combo)
        
        ros_controls.addStretch()
        
        kill_btn = QPushButton("🛑 Kill Selected")
        kill_btn.clicked.connect(self.kill_selected_process)
        kill_btn.setMaximumWidth(100)
        ros_controls.addWidget(kill_btn)
        
        ros_layout.addLayout(ros_controls)
        
        # Node resource table
        self.ros_resource_table = QTableWidget()
        self.ros_resource_table.setColumnCount(7)
        self.ros_resource_table.setHorizontalHeaderLabels([
            "Node", "PID", "CPU %", "Memory MB", "Threads", "Power W", "Status"
        ])
        
        # Configure table
        ros_header = self.ros_resource_table.horizontalHeader()
        ros_header.setSectionResizeMode(0, QHeaderView.Stretch)
        for i in range(1, 7):
            ros_header.setSectionResizeMode(i, QHeaderView.ResizeToContents)
        
        self.ros_resource_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.ros_resource_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.ros_resource_table.setSortingEnabled(True)
        self.ros_resource_table.setMinimumHeight(250)
        
        ros_layout.addWidget(self.ros_resource_table)
        ros_group.setLayout(ros_layout)
        layout.addWidget(ros_group)
        
        # Power Efficiency Recommendations
        efficiency_group = QGroupBox("💡 Optimization Recommendations")
        efficiency_layout = QVBoxLayout()
        
        self.recommendations = QTextEdit()
        self.recommendations.setMaximumHeight(120)
        self.recommendations.setReadOnly(True)
        self.recommendations.setFont(QFont("Arial", 9))
        efficiency_layout.addWidget(self.recommendations)
        
        efficiency_group.setLayout(efficiency_layout)
        layout.addWidget(efficiency_group)
        
        self.setLayout(layout)
        
    def update_system_metrics(self):
        """Update all system metrics"""
        self.update_hardware_metrics()
        self.update_ros_resources()
        self.generate_recommendations()
        
    def update_hardware_metrics(self):
        """Update hardware-specific metrics"""
        try:
            current_time = time.time()
            time_diff = current_time - self.prev_time
            
            # CPU Usage
            cpu_percent = psutil.cpu_percent(interval=1)
            self.cpu_usage.setValue(int(cpu_percent))
            self.cpu_history.append(cpu_percent)
            
            # CPU Frequency
            if hasattr(psutil, 'cpu_freq'):
                freq = psutil.cpu_freq()
                if freq:
                    self.cpu_freq.setText(f"Frequency: {freq.current:.0f} MHz")
            
            # CPU Cores
            self.cpu_cores.setText(f"Cores: {psutil.cpu_count()} (Logical: {psutil.cpu_count(logical=True)})")
            
            # CPU Temperature (Linux only)
            try:
                temp = self.get_cpu_temperature()
                if temp:
                    self.cpu_temp.setText(f"Temperature: {temp}°C")
                    if float(temp) > 80:
                        self.cpu_temp.setStyleSheet("color: #ff6b4a; font-weight: bold;")
                    else:
                        self.cpu_temp.setStyleSheet("color: #cccccc;")
            except:
                self.cpu_temp.setText("Temperature: N/A")
            
            # Memory
            memory = psutil.virtual_memory()
            self.memory_usage.setValue(int(memory.percent))
            self.memory_total.setText(f"Total: {memory.total / 1024 / 1024 / 1024:.1f} GB")
            self.memory_available.setText(f"Available: {memory.available / 1024 / 1024:.0f} MB")
            self.memory_used.setText(f"Used: {memory.used / 1024 / 1024 / 1024:.1f} GB")
            self.memory_history.append(memory.percent)
            
            # Disk I/O
            disk_io = psutil.disk_io_counters()
            if disk_io:
                if self.prev_disk_io and time_diff > 0:
                    read_speed = (disk_io.read_bytes - self.prev_disk_io.read_bytes) / time_diff / 1024 / 1024
                    write_speed = (disk_io.write_bytes - self.prev_disk_io.write_bytes) / time_diff / 1024 / 1024
                    self.disk_read.setText(f"Read: {read_speed:.1f} MB/s")
                    self.disk_write.setText(f"Write: {write_speed:.1f} MB/s")
                self.prev_disk_io = disk_io
            
            # Disk Usage
            try:
                disk_usage = psutil.disk_usage('/')
                self.disk_usage.setText(f"Usage: {disk_usage.percent:.1f}%")
            except:
                self.disk_usage.setText("Usage: N/A")
            
            # Network
            net_io = psutil.net_io_counters()
            if net_io:
                if self.prev_net_io and time_diff > 0:
                    up_speed = (net_io.bytes_sent - self.prev_net_io.bytes_sent) / time_diff / 1024
                    down_speed = (net_io.bytes_recv - self.prev_net_io.bytes_recv) / time_diff / 1024
                    self.network_up.setText(f"Upload: {up_speed:.0f} KB/s")
                    self.network_down.setText(f"Download: {down_speed:.0f} KB/s")
                self.prev_net_io = net_io
            
            # Network connections
            try:
                connections = len(psutil.net_connections())
                self.network_connections.setText(f"Connections: {connections}")
            except:
                self.network_connections.setText("Connections: N/A")
                
            self.prev_time = current_time
                
        except Exception as e:
            print(f"Hardware monitoring error: {e}")
    
    def get_cpu_temperature(self):
        """Get CPU temperature (Linux specific)"""
        try:
            if os.path.exists('/sys/class/thermal/thermal_zone0/temp'):
                with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                    temp = float(f.read().strip()) / 1000.0
                    return f"{temp:.1f}"
            # Try alternative path
            elif os.path.exists('/proc/acpi/thermal_zone/THM0/temperature'):
                with open('/proc/acpi/thermal_zone/THM0/temperature', 'r') as f:
                    temp = float(f.read().strip().split()[-1])
                    return f"{temp:.1f}"
        except:
            pass
        return None
    
    def update_ros_resources(self):
        """Update ROS 2 specific resource usage"""
        try:
            # Get ROS 2 processes
            ros_processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info', 'num_threads', 'status']):
                try:
                    process_name = proc.info['name'].lower()
                    if any(ros_indicator in process_name for ros_indicator in 
                          ['ros', 'rcl', 'node', 'launch', 'tf', 'slam', 'nav', 'move']):
                        
                        cpu_percent = proc.info['cpu_percent'] or 0
                        memory_bytes = proc.info['memory_info'].rss if proc.info['memory_info'] else 0
                        memory_mb = memory_bytes / 1024 / 1024
                        
                        # Estimate power
                        power_w = self.estimate_power(cpu_percent, memory_bytes)
                        
                        ros_processes.append({
                            'name': proc.info['name'],
                            'pid': proc.info['pid'],
                            'cpu': cpu_percent,
                            'memory': memory_mb,
                            'threads': proc.info['num_threads'] or 0,
                            'power': power_w,
                            'status': proc.info['status']
                        })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Sort processes
            sort_key = self.ros_sort_combo.currentText().lower()
            if sort_key == 'power':
                ros_processes.sort(key=lambda x: x['power'], reverse=True)
            elif sort_key == 'cpu':
                ros_processes.sort(key=lambda x: x['cpu'], reverse=True)
            elif sort_key == 'memory':
                ros_processes.sort(key=lambda x: x['memory'], reverse=True)
            else:  # name
                ros_processes.sort(key=lambda x: x['name'])
            
            self.ros_resource_table.setRowCount(len(ros_processes))
            
            for row, proc in enumerate(ros_processes):
                # Name
                name_item = QTableWidgetItem(proc['name'])
                
                # PID
                pid_item = QTableWidgetItem(str(proc['pid']))
                
                # CPU
                cpu_item = QTableWidgetItem(f"{proc['cpu']:.1f}%")
                if proc['cpu'] > 50:
                    cpu_item.setBackground(QColor(255, 107, 74, 50))
                
                # Memory
                memory_item = QTableWidgetItem(f"{proc['memory']:.1f} MB")
                if proc['memory'] > 100:  # Highlight processes using >100MB
                    memory_item.setBackground(QColor(255, 206, 84, 50))
                
                # Threads
                threads_item = QTableWidgetItem(str(proc['threads']))
                
                # Power
                power_item = QTableWidgetItem(f"{proc['power']:.2f} W")
                if proc['power'] > 5.0:
                    power_item.setBackground(QColor(255, 107, 74, 50))
                
                # Status
                status_item = QTableWidgetItem(proc['status'])
                if proc['status'] == 'running':
                    status_item.setForeground(QColor(46, 204, 113))
                else:
                    status_item.setForeground(QColor(241, 196, 15))
                
                self.ros_resource_table.setItem(row, 0, name_item)
                self.ros_resource_table.setItem(row, 1, pid_item)
                self.ros_resource_table.setItem(row, 2, cpu_item)
                self.ros_resource_table.setItem(row, 3, memory_item)
                self.ros_resource_table.setItem(row, 4, threads_item)
                self.ros_resource_table.setItem(row, 5, power_item)
                self.ros_resource_table.setItem(row, 6, status_item)
                
        except Exception as e:
            print(f"ROS resource monitoring error: {e}")
    
    def estimate_power(self, cpu_percent, memory_bytes):
        """Estimate power consumption"""
        memory_mb = memory_bytes / 1024 / 1024
        # More sophisticated power estimation
        base_power = 2.0  # Base power for any process
        cpu_power = (cpu_percent / 100) * 25  # CPU contribution
        memory_power = (memory_mb / 1024) * 0.3  # Memory contribution
        
        return base_power + cpu_power + memory_power
    
    def kill_selected_process(self):
        """Kill selected ROS process"""
        selected = self.ros_resource_table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Warning", "Please select a process to kill")
            return
            
        row = selected[0].row()
        pid = int(self.ros_resource_table.item(row, 1).text())
        name = self.ros_resource_table.item(row, 0).text()
        
        reply = QMessageBox.question(self, "Confirm Kill", 
                                   f"Are you sure you want to kill process:\n{name} (PID: {pid})?",
                                   QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                process = psutil.Process(pid)
                process.terminate()
                QMessageBox.information(self, "Success", f"Process {name} terminated")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to kill process: {e}")
    
    def generate_recommendations(self):
        """Generate optimization recommendations"""
        recommendations = []
        
        # High CPU usage recommendation
        if self.cpu_history and max(self.cpu_history) > 80:
            recommendations.append("⚠️ High CPU usage detected. Consider optimizing node frequency or using more efficient algorithms.")
        
        # High memory usage
        if self.memory_history and max(self.memory_history) > 85:
            recommendations.append("⚠️ High memory usage. Review node memory allocation and consider data compression.")
        
        # Many ROS processes
        ros_count = self.ros_resource_table.rowCount()
        if ros_count > 15:
            recommendations.append("💡 Many ROS nodes running. Consider combining nodes or using component containers.")
        
        # High power consumption
        total_power = sum(float(self.ros_resource_table.item(i, 5).text().replace(' W', '')) 
                         for i in range(self.ros_resource_table.rowCount()))
        if total_power > 50:
            recommendations.append("💡 High power consumption. Consider optimizing node performance or reducing unnecessary processes.")
        
        # Check for zombie processes
        for i in range(self.ros_resource_table.rowCount()):
            status = self.ros_resource_table.item(i, 6).text()
            if status == 'zombie':
                name = self.ros_resource_table.item(i, 0).text()
                recommendations.append(f"🚨 Zombie process detected: {name}. Consider killing it.")
                break
        
        # Update recommendations
        if recommendations:
            self.recommendations.setPlainText("\n".join(recommendations))
            self.recommendations.setStyleSheet("color: #ff6b4a;")
        else:
            self.recommendations.setPlainText("✅ System running efficiently. No optimization needed.")
            self.recommendations.setStyleSheet("color: #2ecc71;")