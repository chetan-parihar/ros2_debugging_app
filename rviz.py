import sys
import os
import subprocess
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QWidget, 
                             QMessageBox, QLabel, QComboBox, QCheckBox)
from PyQt5.QtCore import QProcess

class SimpleRVizLauncher(QMainWindow):
    def __init__(self):
        super().__init__()
        self.rviz_process = None
        self.init_ui()
        
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("RViz2 Configuration Launcher")
        self.setGeometry(100, 100, 400, 300)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        
        # Title
        title = QLabel("RViz2 Launcher")
        title.setStyleSheet("font-weight: bold; font-size: 16px;")
        layout.addWidget(title)
        
        # Configuration options
        config_label = QLabel("Configuration:")
        layout.addWidget(config_label)
        
        self.config_combo = QComboBox()
        self.config_combo.addItem("Default configuration")
        self.config_combo.addItem("Empty configuration")
        # Add more configurations as needed
        layout.addWidget(self.config_combo)
        
        # Options
        self.fixed_window = QCheckBox("Start with fixed window size")
        self.fixed_window.setChecked(True)
        layout.addWidget(self.fixed_window)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.start_button = QPushButton("Launch RViz2")
        self.start_button.clicked.connect(self.launch_rviz)
        button_layout.addWidget(self.start_button)
        
        self.stop_button = QPushButton("Stop RViz2")
        self.stop_button.clicked.connect(self.stop_rviz)
        self.stop_button.setEnabled(False)
        button_layout.addWidget(self.stop_button)
        
        layout.addLayout(button_layout)
        
        # Status
        self.status_label = QLabel("Ready to launch RViz2")
        layout.addWidget(self.status_label)
        
        layout.addStretch()
        
    def launch_rviz(self):
        """Launch RViz2 with selected configuration"""
        try:
            # Build command based on configuration
            cmd = ['rviz2']
            
            config_index = self.config_combo.currentIndex()
            if config_index == 1:  # Empty configuration
                cmd.extend(['-d', ''])
            
            # Start process
            self.rviz_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            self.start_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            self.status_label.setText("RViz2 is running...")
            
            # Monitor process
            self.monitor_process()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to launch RViz2: {str(e)}")
    
    def monitor_process(self):
        """Monitor the RViz2 process"""
        if self.rviz_process and self.rviz_process.poll() is None:
            # Process is still running
            QApplication.processEvents()
            # Check again after 1 second
            from PyQt5.QtCore import QTimer
            QTimer.singleShot(1000, self.monitor_process)
        elif self.rviz_process:
            # Process has finished
            self.on_rviz_finished()
    
    def on_rviz_finished(self):
        """Called when RViz2 finishes"""
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.status_label.setText("RViz2 has stopped")
        self.rviz_process = None
    
    def stop_rviz(self):
        """Stop RViz2"""
        if self.rviz_process:
            self.rviz_process.terminate()
            try:
                self.rviz_process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.rviz_process.kill()
            self.on_rviz_finished()
    
    def closeEvent(self, event):
        """Handle application closing"""
        self.stop_rviz()
        event.accept()

def main():
    if 'ROS_DISTRO' not in os.environ:
        print("Error: ROS 2 environment not sourced!")
        print("Please source your ROS 2 setup file first:")
        print("source /opt/ros/<your-ros-distro>/setup.bash")
        return
    
    app = QApplication(sys.argv)
    window = SimpleRVizLauncher()
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()