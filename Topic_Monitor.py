# Topic_Monitor.py

import sys
import os
import time
import subprocess
from datetime import datetime

# --- EXPLICIT IMPORTS TO PREVENT ERRORS ---
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QSplitter, QGroupBox, QTableWidget, QHeaderView, 
    QSizePolicy, QAbstractItemView, QMenu, QApplication, 
    QTextEdit, QTableWidgetItem, QMessageBox, QLabel, QToolTip
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QRect, QObject
)
from PyQt6.QtGui import (
    QFont, QCursor, QAction, QTextCursor
)

# Try to import shared settings if available, but don't fail if missing
try:
    from imports import *
except ImportError:
    pass 


class TopicEchoThread(QThread):
    """Thread for topic echoing"""
    messageReceived = pyqtSignal(str)
    errorOccurred = pyqtSignal(str)
    finishedSignal = pyqtSignal(bool)  # Custom signal for status
    
    def __init__(self, topic_name, echo_once=False):
        super().__init__()
        self.topic_name = topic_name
        self.echo_once = echo_once
        self.should_stop = False
        self.process = None
        
    def run(self):
        """Run the echo process using ros2 command line"""
        try:
            cmd = []
            if self.echo_once:
                # Use --once flag for single message
                cmd = ['ros2', 'topic', 'echo', self.topic_name, '--once']
                
                # FIX FOR TRUNCATION:
                # If the topic is robot_description, we explicitly ask for the 'data' field.
                if 'robot_description' in self.topic_name:
                     cmd = ['ros2', 'topic', 'echo', self.topic_name, '--once', '--field', 'data']
            else:
                # Continuous echo
                cmd = ['ros2', 'topic', 'echo', self.topic_name]
            
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            if self.echo_once:
                self.messageReceived.emit(f"[{timestamp}] 🎯 Echoing topic once: {self.topic_name}")
            else:
                self.messageReceived.emit(f"[{timestamp}] 🔄 Starting continuous echo for: {self.topic_name}")
            self.messageReceived.emit("-" * 50)
            
            # Start the process with environment variable to help line width
            env = os.environ.copy()
            env["RCUTILS_CONSOLE_OUTPUT_FORMAT"] = "[{severity}]: {message}"
            
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True,
                env=env
            )
            
            if self.echo_once:
                # For single echo, wait for completion
                try:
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
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.errorOccurred.emit("Echo timed out waiting for message")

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
        
        # Add clear button for echo output
        clear_echo_btn = QPushButton("🗑️ Clear Output")
        clear_echo_btn.clicked.connect(self.clear_echo_output)
        controls_layout.addWidget(clear_echo_btn)
        
        layout.addLayout(controls_layout)
        
        # USE QSPLITTER FOR RESIZABLE LAYOUT
        splitter = QSplitter(Qt.Orientation.Vertical)
        
        # --- Top Section: Topics Table ---
        topics_group = QGroupBox("📡 Topics Information")
        topics_layout = QVBoxLayout()
        
        self.topics_table = QTableWidget()
        self.topics_table.setColumnCount(6)
        self.topics_table.setHorizontalHeaderLabels([
            "Topic", "Type", "Publishers", "Subscribers", "Rate (Hz)", "Frame ID"
        ])
        
        # Make table adjustable and read-only
        header = self.topics_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)  # Topic column stretches
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)

        self.topics_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.topics_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.topics_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        
        # Connect signals
        self.topics_table.doubleClicked.connect(self.on_topic_double_clicked)
        self.topics_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.topics_table.customContextMenuRequested.connect(self.show_context_menu)
        self.topics_table.itemSelectionChanged.connect(self.on_topic_selected)
        
        topics_layout.addWidget(self.topics_table)
        topics_group.setLayout(topics_layout)
        
        splitter.addWidget(topics_group)
        
        # --- Bottom Section: Echo Output ---
        echo_group = QGroupBox("🔊 Topic Echo (Double-click any topic to echo once)")
        echo_layout = QVBoxLayout()
        
        self.echo_output = QTextEdit()
        # Remove fixed height constraints to allow splitter to work
        self.echo_output.setFont(QFont("Courier", 9))
        self.echo_output.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        echo_layout.addWidget(self.echo_output)
        
        echo_group.setLayout(echo_layout)
        
        splitter.addWidget(echo_group)
        
        # Set initial sizes (Topics table bigger than Echo)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        
        layout.addWidget(splitter)
        
        self.setLayout(layout)
        
    def show_context_menu(self, position):
        """Show right-click context menu for copying topic name or frame ID"""
        
        # STOP TIMER TO PREVENT CRASHES/COPY FAILURES
        self.update_timer.stop()
        
        try:
            # Determine which cell was clicked
            index = self.topics_table.indexAt(position)
            row = index.row()
            col = index.column()
            
            # Check for valid row
            if row < 0 or row >= self.topics_table.rowCount():
                return
            
            # Get the item for the row and column
            topic_name_item = self.topics_table.item(row, 0)
            target_item = self.topics_table.item(row, col)
            
            if not topic_name_item:
                return

            menu = QMenu(self)
            
            # Default action: Copy Topic Name
            copy_action_topic = menu.addAction("📋 Copy Topic Name")
            
            # Special action for Frame ID column (index 5)
            if col == 5 and target_item:
                frame_id = target_item.text()
                # Only offer to copy Frame ID if it has actual content
                if frame_id and frame_id != 'Double click here':
                    # Add specific action for Frame ID
                    copy_action_frame_id = menu.addAction("📌 Copy Frame ID")
            
            # Display the context menu
            action = menu.exec(self.topics_table.mapToGlobal(position))
            
            # Execute the selected action
            if action:
                text_to_copy = ""
                if action.text() == "📋 Copy Topic Name":
                    text_to_copy = topic_name_item.text()
                elif action.text() == "📌 Copy Frame ID":
                    if target_item:
                         text_to_copy = target_item.text()
                    else:
                         return 

                QApplication.clipboard().setText(text_to_copy)
                
                # Show brief feedback
                QToolTip.showText(QCursor.pos(), f"Copied: {text_to_copy}", self, QRect(), 2000)
                
        except Exception as e:
            print(f"Error in context menu: {e}")
        finally:
            # ALWAYS RESTART TIMER
            self.update_timer.start(1000)
        
    def on_topic_selected(self):
        """Handle topic selection change - single click"""
        selected_items = self.topics_table.selectedItems()
        if selected_items:
            row = selected_items[0].row()
            topic_name_item = self.topics_table.item(row, 0)
            if topic_name_item:
                topic_name = topic_name_item.text()
                self.current_echo_topic = topic_name
        
    def on_topic_double_clicked(self, index):
        """Handle double-click on topic - echo once or get frame_id"""
        current_row = index.row()
        current_col = index.column()
        
        if current_row >= 0:
            topic_name = self.topics_table.item(current_row, 0).text()
            self.current_echo_topic = topic_name
            
            if current_col == 5:  # Frame ID column
                # Get frame_id on demand
                frame_id = self.get_frame_id_for_topic(topic_name)
                self.topics_table.setItem(current_row, 5, QTableWidgetItem(frame_id))
            else:
                # Echo the topic once immediately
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
            
    def echo_selected_topic_once(self):
        """Echo one message from the selected topic"""
        if not self.current_echo_topic:
            QMessageBox.warning(self, "Warning", "Please select a topic first")
            return
            
        topic_name = self.current_echo_topic
        
        # Don't start if another echo is already running
        if self.echo_thread and self.echo_thread.isRunning():
            QMessageBox.information(self, "Info", "Please wait for previous echo to complete")
            return
            
        # Clear previous output
        self.echo_output.clear()
        
        # Create and start echo thread for single message
        self.echo_thread = TopicEchoThread(topic_name, echo_once=True)
        self.echo_thread.messageReceived.connect(self.display_echo_message)
        self.echo_thread.errorOccurred.connect(self.display_echo_error)
        
        # CRASH FIX: Separate status logic from thread cleanup
        self.echo_thread.finishedSignal.connect(self.on_echo_status)
        self.echo_thread.finished.connect(self.on_thread_cleanup)
        
        self.echo_thread.start()
            
    def clear_echo_output(self):
        """Clear the echo output area"""
        self.echo_output.clear()
    
    def on_echo_status(self, success):
        """Handle logic when echo finishes (update UI, logs, etc)"""
        # This method is called by the custom signal from inside the thread.
        # Do NOT set self.echo_thread = None here.
        pass

    def on_thread_cleanup(self):
        """Clean up the thread reference only after it has fully stopped"""
        # This is called by the QThread.finished signal
        self.echo_thread = None
            
    def display_echo_message(self, message: str):
        """Display echo message in the output area"""
        self.echo_output.append(message)
        # Scroll to bottom
        cursor = self.echo_output.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.echo_output.setTextCursor(cursor)
        
    def display_echo_error(self, error: str):
        """Display echo error"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        self.echo_output.append(f"[{timestamp}] ❌ {error}")













# # Topic_Monitor.py

# from imports import *

# class TopicEchoThread(QThread):
#     """Thread for topic echoing"""
#     messageReceived = pyqtSignal(str)
#     errorOccurred = pyqtSignal(str)
#     finishedSignal = pyqtSignal(bool)  # Custom signal for status
    
#     def __init__(self, topic_name, echo_once=False):
#         super().__init__()
#         self.topic_name = topic_name
#         self.echo_once = echo_once
#         self.should_stop = False
#         self.process = None
        
#     def run(self):
#         """Run the echo process using ros2 command line"""
#         try:
#             cmd = []
#             if self.echo_once:
#                 # Use --once flag for single message
#                 cmd = ['ros2', 'topic', 'echo', self.topic_name, '--once']
                
#                 # FIX FOR TRUNCATION:
#                 # If the topic is robot_description, we explicitly ask for the 'data' field.
#                 # This prevents the output from being truncated (e.g., "data: '<?xml...")
#                 # and shows the raw XML string instead.
#                 if 'robot_description' in self.topic_name:
#                      cmd = ['ros2', 'topic', 'echo', self.topic_name, '--once', '--field', 'data']
#             else:
#                 # Continuous echo
#                 cmd = ['ros2', 'topic', 'echo', self.topic_name]
            
#             timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
#             if self.echo_once:
#                 self.messageReceived.emit(f"[{timestamp}] 🎯 Echoing topic once: {self.topic_name}")
#             else:
#                 self.messageReceived.emit(f"[{timestamp}] 🔄 Starting continuous echo for: {self.topic_name}")
#             self.messageReceived.emit("-" * 50)
            
#             # Start the process
#             # We use a large line width environment variable just in case, though --field fixes most issues
#             env = os.environ.copy()
#             env["RCUTILS_CONSOLE_OUTPUT_FORMAT"] = "[{severity}]: {message}"
            
#             self.process = subprocess.Popen(
#                 cmd,
#                 stdout=subprocess.PIPE,
#                 stderr=subprocess.PIPE,
#                 text=True,
#                 bufsize=1,
#                 universal_newlines=True,
#                 env=env
#             )
            
#             if self.echo_once:
#                 # For single echo, wait for completion
#                 try:
#                     stdout, stderr = self.process.communicate(timeout=10)
                    
#                     if self.process.returncode == 0:
#                         if stdout.strip():
#                             timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
#                             self.messageReceived.emit(f"[{timestamp}] Message received:")
#                             self.messageReceived.emit(stdout.strip())
#                         else:
#                             self.messageReceived.emit("No message content received")
#                     else:
#                         if "Unknown topic" in stderr or "not found" in stderr:
#                             self.errorOccurred.emit(f"Topic '{self.topic_name}' not found")
#                         else:
#                             self.errorOccurred.emit(f"Echo failed: {stderr.strip()}")
#                 except subprocess.TimeoutExpired:
#                     self.process.kill()
#                     self.errorOccurred.emit("Echo timed out waiting for message")

#                 self.finishedSignal.emit(True)
#             else:
#                 # Continuous echo - read output until stopped
#                 while not self.should_stop and self.process.poll() is None:
#                     line = self.process.stdout.readline()
#                     if line:
#                         timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
#                         self.messageReceived.emit(f"[{timestamp}] {line.strip()}")
                    
#                     # Small delay to prevent excessive CPU usage
#                     time.sleep(0.01)
                
#                 # If we broke out due to stop signal, terminate the process
#                 if self.should_stop:
#                     if self.process and self.process.poll() is None:
#                         self.process.terminate()
#                         try:
#                             self.process.wait(timeout=1)
#                         except subprocess.TimeoutExpired:
#                             self.process.kill()
                    
#                     timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
#                     self.messageReceived.emit(f"[{timestamp}] ⏹️ Echo stopped by user")
#                     self.finishedSignal.emit(False)
#                 else:
#                     # Process ended naturally
#                     stdout, stderr = self.process.communicate()
#                     if self.process.returncode != 0:
#                         self.errorOccurred.emit(f"Echo process ended with error: {stderr.strip()}")
#                     self.finishedSignal.emit(True)
                
#         except Exception as e:
#             self.errorOccurred.emit(f"Echo failed: {str(e)}")
#             self.finishedSignal.emit(True)
            
#     def stop(self):
#         """Stop the continuous echo"""
#         self.should_stop = True


# class TopicsMonitorWidget(QWidget):
#     """Widget for monitoring ROS 2 topics"""
    
#     def __init__(self, ros_collector):
#         super().__init__()
#         self.ros_collector = ros_collector
#         self.echo_thread = None
#         self.current_echo_topic = None
#         self.is_echoing = False
#         self.setup_ui()
        
#         # Update timer
#         self.update_timer = QTimer()
#         self.update_timer.timeout.connect(self.update_topics_display)
#         self.update_timer.start(1000)
        
#     def setup_ui(self):
#         # Use a layout that supports resizing
#         layout = QVBoxLayout()
#         layout.setContentsMargins(5, 5, 5, 5)
#         layout.setSpacing(5)
        
#         # Controls
#         controls_layout = QHBoxLayout()
        
#         refresh_btn = QPushButton("🔄 Refresh")
#         refresh_btn.clicked.connect(self.refresh_topics)
#         controls_layout.addWidget(refresh_btn)
        
#         controls_layout.addStretch()
        
#         # Add clear button for echo output
#         clear_echo_btn = QPushButton("🗑️ Clear Output")
#         clear_echo_btn.clicked.connect(self.clear_echo_output)
#         controls_layout.addWidget(clear_echo_btn)
        
#         layout.addLayout(controls_layout)
        
#         # USE QSPLITTER FOR RESIZABLE LAYOUT
#         splitter = QSplitter(Qt.Vertical)
        
#         # --- Top Section: Topics Table ---
#         topics_group = QGroupBox("📡 Topics Information")
#         topics_layout = QVBoxLayout()
        
#         self.topics_table = QTableWidget()
#         self.topics_table.setColumnCount(6)
#         self.topics_table.setHorizontalHeaderLabels([
#             "Topic", "Type", "Publishers", "Subscribers", "Rate (Hz)", "Frame ID"
#         ])
        
#         # Make table adjustable and read-only
#         header = self.topics_table.horizontalHeader()
#         header.setSectionResizeMode(0, QHeaderView.Stretch)  # Topic column stretches
#         header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
#         header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
#         header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
#         header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
#         header.setSectionResizeMode(5, QHeaderView.ResizeToContents)

#         self.topics_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
#         self.topics_table.setSelectionBehavior(QAbstractItemView.SelectRows)
#         self.topics_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        
#         # Connect signals
#         self.topics_table.doubleClicked.connect(self.on_topic_double_clicked)
#         self.topics_table.setContextMenuPolicy(Qt.CustomContextMenu)
#         self.topics_table.customContextMenuRequested.connect(self.show_context_menu)
#         self.topics_table.itemSelectionChanged.connect(self.on_topic_selected)
        
#         topics_layout.addWidget(self.topics_table)
#         topics_group.setLayout(topics_layout)
        
#         splitter.addWidget(topics_group)
        
#         # --- Bottom Section: Echo Output ---
#         echo_group = QGroupBox("🔊 Topic Echo (Double-click any topic to echo once)")
#         echo_layout = QVBoxLayout()
        
#         self.echo_output = QTextEdit()
#         # Remove fixed height constraints to allow splitter to work
#         self.echo_output.setFont(QFont("Courier", 9))
#         self.echo_output.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
#         echo_layout.addWidget(self.echo_output)
        
#         echo_group.setLayout(echo_layout)
        
#         splitter.addWidget(echo_group)
        
#         # Set initial sizes (Topics table bigger than Echo)
#         splitter.setStretchFactor(0, 3)
#         splitter.setStretchFactor(1, 1)
        
#         layout.addWidget(splitter)
        
#         self.setLayout(layout)
        
#     def show_context_menu(self, position):
#         """Show right-click context menu for copying topic name or frame ID"""
        
#         # STOP TIMER TO PREVENT CRASHES/COPY FAILURES
#         self.update_timer.stop()
        
#         try:
#             # Determine which cell was clicked
#             index = self.topics_table.indexAt(position)
#             row = index.row()
#             col = index.column()
            
#             # Check for valid row
#             if row < 0 or row >= self.topics_table.rowCount():
#                 return
            
#             # Get the item for the row and column
#             topic_name_item = self.topics_table.item(row, 0)
#             target_item = self.topics_table.item(row, col)
            
#             if not topic_name_item:
#                 return

#             menu = QMenu(self)
            
#             # Default action: Copy Topic Name
#             copy_action_topic = menu.addAction("📋 Copy Topic Name")
            
#             # Special action for Frame ID column (index 5)
#             if col == 5 and target_item:
#                 frame_id = target_item.text()
#                 # Only offer to copy Frame ID if it has actual content
#                 if frame_id and frame_id != 'Double click here':
#                     # Add specific action for Frame ID
#                     copy_action_frame_id = menu.addAction("📌 Copy Frame ID")
            
#             # Display the context menu
#             action = menu.exec_(self.topics_table.mapToGlobal(position))
            
#             # Execute the selected action
#             if action:
#                 text_to_copy = ""
#                 if action.text() == "📋 Copy Topic Name":
#                     text_to_copy = topic_name_item.text()
#                 elif action.text() == "📌 Copy Frame ID":
#                     if target_item:
#                          text_to_copy = target_item.text()
#                     else:
#                          return 

#                 QApplication.clipboard().setText(text_to_copy)
                
#                 # Show brief feedback
#                 QToolTip.showText(QCursor.pos(), f"Copied: {text_to_copy}", self, QRect(), 2000)
                
#         except Exception as e:
#             print(f"Error in context menu: {e}")
#         finally:
#             # ALWAYS RESTART TIMER
#             self.update_timer.start(1000)
        
#     def on_topic_selected(self):
#         """Handle topic selection change - single click"""
#         selected_items = self.topics_table.selectedItems()
#         if selected_items:
#             row = selected_items[0].row()
#             topic_name_item = self.topics_table.item(row, 0)
#             if topic_name_item:
#                 topic_name = topic_name_item.text()
#                 self.current_echo_topic = topic_name
        
#     def on_topic_double_clicked(self, index):
#         """Handle double-click on topic - echo once or get frame_id"""
#         current_row = index.row()
#         current_col = index.column()
        
#         if current_row >= 0:
#             topic_name = self.topics_table.item(current_row, 0).text()
#             self.current_echo_topic = topic_name
            
#             if current_col == 5:  # Frame ID column
#                 # Get frame_id on demand
#                 frame_id = self.get_frame_id_for_topic(topic_name)
#                 self.topics_table.setItem(current_row, 5, QTableWidgetItem(frame_id))
#             else:
#                 # Echo the topic once immediately
#                 self.echo_selected_topic_once()
        
#     def refresh_topics(self):
#         """Refresh topics list"""
#         self.ros_collector.update_topics_info()
#         self.update_topics_display()
        
#     def update_topics_display(self):
#         """Update the topics display table"""
#         topics_info = self.ros_collector.topics_info
        
#         self.topics_table.setRowCount(len(topics_info))
        
#         for row, (topic_name, info) in enumerate(topics_info.items()):
#             self.topics_table.setItem(row, 0, QTableWidgetItem(topic_name))
#             self.topics_table.setItem(row, 1, QTableWidgetItem(info['type']))
#             self.topics_table.setItem(row, 2, QTableWidgetItem(str(info['publishers'])))
#             self.topics_table.setItem(row, 3, QTableWidgetItem(str(info['subscribers'])))
#             self.topics_table.setItem(row, 4, QTableWidgetItem(f"{info['rate']:.1f}"))
#             self.topics_table.setItem(row, 5, QTableWidgetItem(info.get('frame_id', 'Double click here')))
            
#     def get_frame_id_for_topic(self, topic_name):
#         """Get frame_id for a specific topic on demand"""
#         try:
#             frame_id = self.ros_collector.get_topic_frame_id(topic_name)
#             # Update the topic info with the frame_id
#             if topic_name in self.ros_collector.topics_info:
#                 self.ros_collector.topics_info[topic_name]['frame_id'] = frame_id
#             return frame_id
#         except Exception as e:
#             return "Error getting frame_id"
            
#     def echo_selected_topic_once(self):
#         """Echo one message from the selected topic"""
#         if not self.current_echo_topic:
#             QMessageBox.warning(self, "Warning", "Please select a topic first")
#             return
            
#         topic_name = self.current_echo_topic
        
#         # Don't start if another echo is already running
#         if self.echo_thread and self.echo_thread.isRunning():
#             QMessageBox.information(self, "Info", "Please wait for previous echo to complete")
#             return
            
#         # Clear previous output
#         self.echo_output.clear()
        
#         # Create and start echo thread for single message
#         self.echo_thread = TopicEchoThread(topic_name, echo_once=True)
#         self.echo_thread.messageReceived.connect(self.display_echo_message)
#         self.echo_thread.errorOccurred.connect(self.display_echo_error)
        
#         # CRASH FIX: Separate status logic from thread cleanup
#         self.echo_thread.finishedSignal.connect(self.on_echo_status)
#         self.echo_thread.finished.connect(self.on_thread_cleanup)
        
#         self.echo_thread.start()
            
#     def clear_echo_output(self):
#         """Clear the echo output area"""
#         self.echo_output.clear()
    
#     def on_echo_status(self, success):
#         """Handle logic when echo finishes (update UI, logs, etc)"""
#         # This method is called by the custom signal from inside the thread.
#         # Do NOT set self.echo_thread = None here.
#         pass

#     def on_thread_cleanup(self):
#         """Clean up the thread reference only after it has fully stopped"""
#         # This is called by the QThread.finished signal
#         self.echo_thread = None
            
#     def display_echo_message(self, message: str):
#         """Display echo message in the output area"""
#         self.echo_output.append(message)
#         # Scroll to bottom
#         cursor = self.echo_output.textCursor()
#         cursor.movePosition(QTextCursor.End)
#         self.echo_output.setTextCursor(cursor)
        
#     def display_echo_error(self, error: str):
#         """Display echo error"""
#         timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
#         self.echo_output.append(f"[{timestamp}] ❌ {error}")