# ROS2DebugApp.py

from imports import *

from NodesGraph import *
from Performance import *
from ROS2InfoCollector import *
from TFTree import *
from Topic_Monitor import * 
from Utilities import * 

class ROS2DebugApp(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.setup_dark_theme()
        self.setup_ui()
        
        # Initialize ROS 2 in a proper way
        self.init_ros()
        
        # Initialize system monitoring
        self.process = psutil.Process()
        self.system_monitor_timer = QTimer()
        self.system_monitor_timer.timeout.connect(self.update_system_resources)
        self.system_monitor_timer.start(5000)  # Update every 5 seconds
        
    def init_ros(self):
        """Initialize ROS 2 system"""
        try:
            # Check if ROS is already initialized
            if not rclpy.ok():
                rclpy.init()
                
            self.ros_collector = ROS2InfoCollector()
            
            # Start ROS executor in a separate thread using threading module
            self.executor = MultiThreadedExecutor()
            self.executor.add_node(self.ros_collector)
            
            # Use standard threading instead of QThread for ROS
            self.ros_thread = threading.Thread(target=self.run_ros_executor, daemon=True)
            self.ros_thread.start()
            
            # Setup tabs after ROS initialization
            QTimer.singleShot(500, self.setup_tabs)
            
        except Exception as e:
            QMessageBox.critical(self, "ROS 2 Error", f"Failed to initialize ROS 2: {e}\n\nMake sure ROS 2 is properly installed and sourced.")
            sys.exit(1)
            
    def run_ros_executor(self):
        """Run ROS executor in separate thread"""
        try:
            while rclpy.ok():
                self.executor.spin_once(timeout_sec=0.1)
        except Exception as e:
            print(f"ROS executor error: {e}")
            
    def setup_dark_theme(self):
        """Setup dark theme for the application"""
        dark_palette = QPalette()
        
        # Window colors
        dark_palette.setColor(QPalette.Window, QColor(43, 43, 43))
        dark_palette.setColor(QPalette.WindowText, QColor(255, 255, 255))
        
        # Base colors
        dark_palette.setColor(QPalette.Base, QColor(35, 35, 35))
        dark_palette.setColor(QPalette.AlternateBase, QColor(53, 53, 53))
        
        # Text colors
        dark_palette.setColor(QPalette.Text, QColor(255, 255, 255))
        dark_palette.setColor(QPalette.BrightText, QColor(255, 0, 0))
        
        # Button colors
        dark_palette.setColor(QPalette.Button, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.ButtonText, QColor(255, 255, 255))
        
        # Highlight colors
        dark_palette.setColor(QPalette.Highlight, QColor(74, 158, 255))
        dark_palette.setColor(QPalette.HighlightedText, QColor(0, 0, 0))
        
        QApplication.instance().setPalette(dark_palette)
        
        # Enhanced dark stylesheet
        dark_stylesheet = """
            QMainWindow {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QWidget {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QTabWidget::pane {
                border: 1px solid #555555;
                background-color: #2b2b2b;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #353535;
                color: #ffffff;
                padding: 10px 20px;
                margin-right: 2px;
                border-radius: 6px 6px 0 0;
                font-weight: 500;
                min-width: 120px;
            }
            QTabBar::tab:selected {
                background-color: #4a9eff;
                color: #000000;
                font-weight: bold;
            }
            QTabBar::tab:hover:!selected {
                background-color: #4a4a4a;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #555555;
                border-radius: 8px;
                margin-top: 15px;
                padding-top: 15px;
                background-color: #353535;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px 0 8px;
                color: #4a9eff;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton {
                background-color: #4a4a4a;
                border: 1px solid #666666;
                color: #ffffff;
                padding: 8px 16px;
                border-radius: 6px;
                font-weight: 500;
                min-height: 20px;
            }
            QPushButton:hover {
                background-color: #5a5a5a;
                border-color: #777777;
            }
            QPushButton:pressed {
                background-color: #3a3a3a;
            }
            QPushButton:disabled {
                background-color: #333333;
                color: #666666;
                border-color: #444444;
            }
            QTableWidget {
                gridline-color: #555555;
                background-color: #2b2b2b;
                alternate-background-color: #353535;
                border: 1px solid #555555;
                border-radius: 4px;
            }
            QTableWidget::item {
                padding: 8px;
                border: none;
            }
            QTableWidget::item:selected {
                background-color: #4a9eff;
                color: #000000;
            }
            QTableWidget::item:hover {
                background-color: #404040;
            }
            QHeaderView::section {
                background-color: #4a4a4a;
                color: #ffffff;
                padding: 8px;
                border: 1px solid #666666;
                font-weight: bold;
            }
            QTextEdit, QPlainTextEdit {
                background-color: #1a1a1a;
                color: #ffffff;
                border: 1px solid #555555;
                border-radius: 4px;
                padding: 5px;
                selection-background-color: #4a9eff;
            }
            QLineEdit {
                background-color: #353535;
                color: #ffffff;
                border: 1px solid #555555;
                border-radius: 4px;
                padding: 8px;
                selection-background-color: #4a9eff;
            }
            QLineEdit:focus {
                border-color: #4a9eff;
            }
            QComboBox {
                background-color: #353535;
                color: #ffffff;
                border: 1px solid #555555;
                border-radius: 4px;
                padding: 5px;
                min-width: 100px;
            }
            QComboBox:hover {
                border-color: #777777;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid #ffffff;
                margin-right: 10px;
            }
            QComboBox QAbstractItemView {
                background-color: #353535;
                color: #ffffff;
                border: 1px solid #555555;
                selection-background-color: #4a9eff;
                selection-color: #000000;
            }
            QScrollBar:vertical {
                background: #353535;
                width: 15px;
                border-radius: 7px;
            }
            QScrollBar::handle:vertical {
                background: #555555;
                border-radius: 7px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #666666;
            }
            QScrollBar:horizontal {
                background: #353535;
                height: 15px;
                border-radius: 7px;
            }
            QScrollBar::handle:horizontal {
                background: #555555;
                border-radius: 7px;
                min-width: 20px;
            }
            QScrollBar::handle:horizontal:hover {
                background: #666666;
            }
            QCheckBox {
                color: #ffffff;
                spacing: 5px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
            QCheckBox::indicator:unchecked {
                background-color: #353535;
                border: 2px solid #555555;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                background-color: #4a9eff;
                border: 2px solid #4a9eff;
                border-radius: 3px;
            }
            QLabel {
                color: #ffffff;
            }
            QStatusBar {
                background-color: #353535;
                color: #ffffff;
                border-top: 1px solid #555555;
                padding: 5px;
            }
            QTreeWidget {
                background-color: #2b2b2b;
                color: #ffffff;
                border: 1px solid #555555;
                alternate-background-color: #353535;
            }
            QTreeWidget::item:selected {
                background-color: #4a9eff;
                color: #000000;
            }
            QTreeWidget::item:hover {
                background-color: #404040;
            }
            QListWidget {
                background-color: #2b2b2b;
                color: #ffffff;
                border: 1px solid #555555;
                alternate-background-color: #353535;
            }
            QListWidget::item:selected {
                background-color: #4a9eff;
                color: #000000;
            }
            QListWidget::item:hover {
                background-color: #404040;
            }
            QSpinBox, QDoubleSpinBox {
                background-color: #353535;
                color: #ffffff;
                border: 1px solid #555555;
                border-radius: 4px;
                padding: 5px;
            }
            QSpinBox::up-button, QDoubleSpinBox::up-button {
                background-color: #4a4a4a;
                border: 1px solid #666666;
                border-radius: 2px;
            }
            QSpinBox::down-button, QDoubleSpinBox::down-button {
                background-color: #4a4a4a;
                border: 1px solid #666666;
                border-radius: 2px;
            }
        """
        
        QApplication.instance().setStyleSheet(dark_stylesheet)
            

    def setup_ui(self):
        self.setWindowTitle("🚀 ROS 2 Debug Desktop - Developed by Chetan Parihar")
        
        # Set initial size and make resizable
        self.setGeometry(100, 100, 1400, 900)
        
        # Set window icon (if available)
        try:
            self.setWindowIcon(QIcon.fromTheme("applications-system"))
        except:
            pass
        
        # Create central widget with tabs
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Use a layout that supports resizing
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)  # Add some margins
        layout.setSpacing(5)
        central_widget.setLayout(layout)
        
        # Create tab widget - make it expandable
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.North)
        self.tabs.setDocumentMode(True)
        
        # Set size policy to expand
        self.tabs.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.tabs)
        
        # Status bar with system monitoring
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("🔄 Initializing ROS 2 Debug Desktop...")
        
        # Add a timer to update status bar
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_status_bar)
        self.status_timer.start(5000)  # Update every 5 seconds
        




                # In ROS2DebugApp.py, modify the setup_tabs method:
    def setup_tabs(self):
        if not hasattr(self, 'ros_collector'):
            QTimer.singleShot(500, self.setup_tabs)
            return
            
        try:
            # Topics Monitor
            self.topics_widget = TopicsMonitorWidget(self.ros_collector)
            self.tabs.addTab(self.topics_widget, "📡 Topics Monitor")
            
            # Nodes & Graph
            self.nodes_widget = NodesGraphWidget(self.ros_collector)
            self.tabs.addTab(self.nodes_widget, "🌐 Nodes & Graph")
            
            # TF Tree
            self.tf_widget = TFTreeWidget(self.ros_collector)
            self.tabs.addTab(self.tf_widget, "🌳 TF Tree")
            
            # Performance & Power (Now includes resource analysis and system logs)
            self.perf_widget = PerformanceWidget(self.ros_collector)
            self.tabs.addTab(self.perf_widget, "📊 Performance & Power")
            
            # Utilities
            self.utils_widget = UtilitiesWidget(self.ros_collector)
            self.tabs.addTab(self.utils_widget, "🔧 Utilities")
            
            # Update status bar
            self.status_bar.showMessage("✅ All components loaded successfully")
            
        except Exception as e:
            QMessageBox.critical(self, "Setup Error", f"Failed to setup tabs: {e}")


    def update_system_resources(self):
        """Update system resource usage"""
        try:
            # Get CPU and memory usage
            cpu_percent = self.process.cpu_percent()
            memory_info = self.process.memory_info()
            memory_mb = memory_info.rss / 1024 / 1024
            
            # Store for status bar display
            self.cpu_usage = cpu_percent
            self.memory_usage = memory_mb
            
        except Exception as e:
            self.cpu_usage = 0
            self.memory_usage = 0
            
    def update_status_bar(self):
        """Update the status bar with current system info"""
        if hasattr(self, 'ros_collector'):
            try:
                topics_count = len(self.ros_collector.topics_info)
                nodes_count = len(self.ros_collector.nodes_info)
                active_topics = sum(1 for info in self.ros_collector.topics_info.values() if info['publishers'] > 0)
                
                # Include system resource usage
                cpu_usage = getattr(self, 'cpu_usage', 0)
                memory_usage = getattr(self, 'memory_usage', 0)
                
                status_msg = f"📊 Nodes: {nodes_count} | Topics: {topics_count} | Active: {active_topics} | CPU: {cpu_usage:.1f}% | RAM: {memory_usage:.1f}MB | Developed by Chetan Parihar"
                self.status_bar.showMessage(status_msg)
            except Exception as e:
                self.status_bar.showMessage(f"⚠️ Status update error: {e} | Developed by Chetan Parihar")
        
    def closeEvent(self, event):
        """Handle application close"""
        try:
            # Stop any ongoing operations
            if hasattr(self, 'utils_widget') and self.utils_widget.recording_process:
                self.utils_widget.stop_recording()
                
            # Stop echo operations - Fixed: Check for echo_thread and stop it properly
            if hasattr(self, 'topics_widget') and hasattr(self.topics_widget, 'echo_thread'):
                if self.topics_widget.echo_thread and self.topics_widget.echo_thread.isRunning():
                    self.topics_widget.echo_thread.stop()
                    self.topics_widget.echo_thread.wait(2000)  # Wait up to 2 seconds
                    
            # Stop all timers
            if hasattr(self, 'status_timer'):
                self.status_timer.stop()
            if hasattr(self, 'system_monitor_timer'):
                self.system_monitor_timer.stop()
                
            # Shutdown ROS - with better error handling
            try:
                if hasattr(self, 'executor'):
                    self.executor.shutdown()
                    
                if hasattr(self, 'ros_collector'):
                    self.ros_collector.destroy_node()
                    
                # Give some time for cleanup
                import time
                time.sleep(0.1)
                    
                if rclpy.ok():
                    rclpy.shutdown()
            except Exception as ros_error:
                print(f"ROS shutdown error (non-critical): {ros_error}")
                
            event.accept()
                
        except Exception as e:
            print(f"Error during shutdown: {e}")
            event.accept()



