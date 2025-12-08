# TFTree.py

from imports import *

class LiveTFTreeVisualizationWidget(QWidget):
    """Enhanced tree visualization widget that shows live TF data"""
    
    def __init__(self):
        super().__init__()
        self.tree_data = {}
        self.calculated_width = 1200
        self.calculated_height = 800
        self.setMinimumSize(800, 600)
        
    def update_tree(self, combined_frames):
        """Update with combined live + app frames"""
        self.tree_data = combined_frames
        self.calculate_required_size()
        self.update()
    
    def calculate_required_size(self):
        if not self.tree_data:
            self.calculated_width = 1200
            self.calculated_height = 800
        else:
            num_nodes = len(self.tree_data) + 1
            base_width = max(1200, num_nodes * 250)
            base_height = max(800, num_nodes * 180)
            
            self.calculated_width = min(base_width, 3000)
            self.calculated_height = min(base_height, 2000)
            
        self.setMinimumSize(self.calculated_width, self.calculated_height)
        
    def sizeHint(self):
        return QSize(self.calculated_width, self.calculated_height)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        painter.fillRect(0, 0, self.calculated_width, self.calculated_height, QColor(43, 43, 43))
        
        if not self.tree_data:
            center_rect = QRect(0, 0, self.calculated_width, self.calculated_height)
            painter.setPen(QColor(200, 200, 200))
            painter.setFont(QFont("Arial", 16, QFont.Bold))
            painter.drawText(center_rect, Qt.AlignCenter, 
                           "🌳 No TF Frames Detected\n\nStart ROS nodes with TF publishers\nor create frames on the left")
            return
        
        # Build parent-child relationships
        parent_children = {}
        
        for frame_name, info in self.tree_data.items():
            parent = info.get('parent_frame', 'world')
            if parent not in parent_children:
                parent_children[parent] = []
            parent_children[parent].append((frame_name, info))
        
        # Find all nodes
        all_nodes = set(parent_children.keys())
        for children in parent_children.values():
            for child, _ in children:
                all_nodes.add(child)
        
        # Find root nodes
        root_nodes = set()
        for node in all_nodes:
            is_child = False
            for children in parent_children.values():
                for child, _ in children:
                    if node == child:
                        is_child = True
                        break
                if is_child:
                    break
            if not is_child:
                root_nodes.add(node)
        
        if not root_nodes:
            root_nodes = {'world'}
        
        # Calculate layout parameters
        level_height = max(140, self.calculated_height // max(1, len(all_nodes)))
        x_spacing = max(250, self.calculated_width // max(1, len(all_nodes)))
        
        # Draw trees
        y_start = 80
        current_y = y_start
        
        for root in sorted(root_nodes):
            tree_width = self.calculate_tree_width(parent_children, root, x_spacing)
            start_x = max(tree_width // 2, self.calculated_width // 2)
            
            current_y = self.draw_tree(painter, root, parent_children, start_x, current_y, 
                                     x_spacing, level_height, 0)
            current_y += level_height // 2
    
    def calculate_tree_width(self, parent_children, node, x_spacing):
        if node not in parent_children:
            return x_spacing
        
        total_width = 0
        for child, _ in parent_children[node]:
            child_width = self.calculate_tree_width(parent_children, child, x_spacing)
            total_width += child_width
        
        return max(x_spacing, total_width)
    
    def draw_tree(self, painter, node, parent_children, x, y, x_spacing, level_height, depth):
        # Determine node type and color
        is_live = node in self.tree_data and self.tree_data[node].get('type') == 'live_tf'
        is_app_created = node in self.tree_data and 'process' in self.tree_data[node]
        
        if depth == 0:
            node_color = QColor(74, 158, 255)  # Root - blue
        elif is_app_created:
            node_color = QColor(46, 204, 113)  # App created - green
        elif is_live:
            node_color = QColor(255, 107, 74)  # Live TF - orange
        else:
            node_color = QColor(155, 89, 182)  # Other - purple
            
        text_color = QColor(255, 255, 255)
        
        # Draw node
        node_width = 160
        node_height = 40
        node_rect = QRect(x - node_width//2, y - node_height//2, node_width, node_height)
        
        painter.setBrush(node_color)
        painter.setPen(QPen(QColor(255, 255, 255), 2))
        painter.drawRoundedRect(node_rect, 8, 8)
        
        # Node text with type indicator
        painter.setPen(text_color)
        painter.setFont(QFont("Arial", 10, QFont.Bold))
        
        if node == 'world':
            display_name = '🌐 world'
        elif is_app_created:
            display_name = f'📱 {node}'
        elif is_live:
            display_name = f'🔴 {node}'
        else:
            display_name = node
            
        painter.drawText(node_rect, Qt.AlignCenter, display_name)
        
        # Draw transform info
        if node in self.tree_data and node != 'world':
            info = self.tree_data[node]
            if is_app_created:
                transform_text = f"({info['x']:.1f}, {info['y']:.1f}, {info['z']:.1f})"
                painter.setFont(QFont("Arial", 8))
                painter.setPen(QColor(180, 180, 180))
                painter.drawText(x - 60, y + 60, transform_text)
            elif is_live:
                painter.setFont(QFont("Arial", 8))
                painter.setPen(QColor(180, 180, 180))
                painter.drawText(x - 30, y + 60, "live tf")
        
        # Draw children
        if node in parent_children:
            children = parent_children[node]
            
            if len(children) == 1:
                child_x = x
                child_y = y + level_height
                
                child, info = children[0]
                painter.setPen(QPen(QColor(120, 120, 120), 3))
                painter.drawLine(x, y + node_height//2, child_x, child_y - node_height//2)
                
                self.draw_arrow(painter, x, y + node_height//2, child_x, child_y - node_height//2)
                
                return self.draw_tree(painter, child, parent_children, child_x, child_y, 
                                    x_spacing, level_height, depth + 1)
            else:
                total_width = (len(children) - 1) * x_spacing
                start_x = x - total_width // 2
                child_y = y + level_height
                
                max_child_y = child_y
                
                for i, (child, info) in enumerate(children):
                    child_x = start_x + i * x_spacing
                    
                    painter.setPen(QPen(QColor(120, 120, 120), 3))
                    painter.drawLine(x, y + node_height//2, child_x, child_y - node_height//2)
                    
                    self.draw_arrow(painter, x, y + node_height//2, child_x, child_y - node_height//2)
                    
                    child_max_y = self.draw_tree(painter, child, parent_children, child_x, child_y, 
                                               x_spacing, level_height, depth + 1)
                    max_child_y = max(max_child_y, child_max_y)
                
                return max_child_y
        else:
            return y + level_height
    
    def draw_arrow(self, painter, x1, y1, x2, y2):
        angle = math.atan2(y2 - y1, x2 - x1)
        arrow_size = 12
        
        point1 = QPointF(
            x2 - arrow_size * math.cos(angle - math.pi / 6),
            y2 - arrow_size * math.sin(angle - math.pi / 6)
        )
        point2 = QPointF(
            x2 - arrow_size * math.cos(angle + math.pi / 6),
            y2 - arrow_size * math.sin(angle + math.pi / 6)
        )
        
        painter.setBrush(QColor(120, 120, 120))
        painter.setPen(QPen(QColor(120, 120, 120), 2))
        
        arrow_head = QPolygonF([QPointF(x2, y2), point1, point2])
        painter.drawPolygon(arrow_head)



class TFTreeWidget(QWidget):
    """Widget for TF tree visualization with left-right layout - OPTIMIZED"""

    def __init__(self, ros_collector=None):
        super().__init__()
        self.ros_collector = ros_collector
        self.active_frames = {}
        self.frame_widgets = []
        self.live_tf_data = {}
        self.tf_update_thread = None
        self.is_updating = False
        self.setup_ui()

    def setup_ui(self):
        # Create a horizontal splitter for left-right layout
        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        
        # Part 1: TF Creator (Left)
        self.tf_creator_widget = self.create_tf_creator()
        splitter.addWidget(self.tf_creator_widget)
        
        # Part 2: TF Tree Display (Right)
        self.tf_tree_widget = self.create_tree_display()
        splitter.addWidget(self.tf_tree_widget)
        
        # Set stretch factors
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([400, 1000])
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(splitter)
        self.setLayout(layout)
        
        # Add first empty TF creation widget
        self.add_new_tf_widget()
        
        # OPTIMIZED: Slower update timer and threaded updates
        self.tf_tree_timer = QTimer()
        self.tf_tree_timer.timeout.connect(self.update_tf_tree_async)
        self.tf_tree_timer.start(5000)  # Update every 5 seconds instead of 2

    def create_tf_creator(self):
        """Create the left part - TF Frame Creator"""
        widget = QWidget()
        widget.setMaximumWidth(450)
        widget.setMinimumWidth(400)
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        layout.setContentsMargins(8, 8, 8, 8)
        
        # Title
        title_label = QLabel("TF Frame Creator")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #4a9eff; margin-bottom: 5px;")
        layout.addWidget(title_label)
        
        # Description
        desc_label = QLabel("Create additional TF frames. Tree shows live + app frames.")
        desc_label.setStyleSheet("color: #cccccc; font-size: 11px; margin-bottom: 10px;")
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)
        
        # Scroll area for multiple TF creation widgets
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        
        # Container for TF widgets
        self.tf_container = QWidget()
        self.tf_container_layout = QVBoxLayout(self.tf_container)
        self.tf_container_layout.setAlignment(Qt.AlignTop)
        self.tf_container_layout.setSpacing(8)
        self.tf_container_layout.setContentsMargins(2, 2, 2, 2)
        
        scroll_area.setWidget(self.tf_container)
        layout.addWidget(scroll_area)
        
        # Button layout
        button_layout = QHBoxLayout()
        
        # Add new TF button
        add_tf_btn = QPushButton("+ Add TF")
        add_tf_btn.clicked.connect(self.add_new_tf_widget)
        add_tf_btn.setStyleSheet("background-color: #4a9eff; color: black; font-weight: bold; padding: 6px; font-size: 11px;")
        add_tf_btn.setMinimumHeight(30)
        button_layout.addWidget(add_tf_btn)
        
        # Stop All Frames Button
        stop_all_btn = QPushButton("Stop All")
        stop_all_btn.clicked.connect(self.stop_all_frames)
        stop_all_btn.setStyleSheet("background-color: #ff4444; color: white; font-weight: bold; padding: 6px; font-size: 11px;")
        stop_all_btn.setMinimumHeight(30)
        button_layout.addWidget(stop_all_btn)
        
        layout.addLayout(button_layout)
        
        # Status label for creator section
        self.creator_status_label = QLabel("Ready to create TF frames")
        self.creator_status_label.setStyleSheet("color: #4a9eff; font-size: 10px; margin-top: 5px;")
        layout.addWidget(self.creator_status_label)
        
        return widget

    def create_tree_display(self):
        """Create the right part - TF Tree Display"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        
        # Title
        title_label = QLabel("Live TF Tree Visualization")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #4a9eff; margin-bottom: 5px;")
        layout.addWidget(title_label)
        
        # Active frames status
        self.active_status_label = QLabel("Loading TF data...")
        self.active_status_label.setStyleSheet("color: #ff6b4a; font-weight: bold; padding: 5px; background-color: #353535; border-radius: 3px; font-size: 11px;")
        self.active_status_label.setWordWrap(True)
        layout.addWidget(self.active_status_label)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        # Refresh button
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.manual_refresh)
        refresh_btn.setMinimumHeight(25)
        controls_layout.addWidget(refresh_btn)
        
        # Auto-refresh toggle
        self.auto_refresh = QCheckBox("Auto-refresh")
        self.auto_refresh.setChecked(True)
        self.auto_refresh.toggled.connect(self.toggle_auto_refresh)
        controls_layout.addWidget(self.auto_refresh)
        
        controls_layout.addStretch()
        
        # Action buttons
        pdf_btn = QPushButton("PDF")
        pdf_btn.clicked.connect(self.generate_pdf)
        pdf_btn.setMinimumHeight(25)
        controls_layout.addWidget(pdf_btn)
        
        rqt_btn = QPushButton("rqt")
        rqt_btn.clicked.connect(self.launch_rqt_graph)
        rqt_btn.setMinimumHeight(25)
        controls_layout.addWidget(rqt_btn)
        
        layout.addLayout(controls_layout)
        
        # Tree visualization area
        self.tree_scroll_area = QScrollArea()
        self.tree_scroll_area.setWidgetResizable(True)
        self.tree_scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.tree_scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.tree_scroll_area.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.tree_scroll_area.setMinimumSize(600, 400)
        
        # Create optimized tree visualization widget
        self.tree_widget = ComprehensiveTFTreeVisualizationWidget()
        self.tree_scroll_area.setWidget(self.tree_widget)
        
        layout.addWidget(self.tree_scroll_area)
        
        # Status label
        self.status_label = QLabel("Tree updates every 5 seconds")
        self.status_label.setStyleSheet("color: #4a9eff; font-size: 10px;")
        layout.addWidget(self.status_label)
        
        return widget

    def toggle_auto_refresh(self, enabled):
        """Toggle auto-refresh on/off"""
        if enabled:
            self.tf_tree_timer.start(5000)  # 5 second intervals
            self.status_label.setText("Auto-refresh enabled (5s intervals)")
        else:
            self.tf_tree_timer.stop()
            self.status_label.setText("Auto-refresh disabled")

    def manual_refresh(self):
        """Manual refresh button"""
        if not self.is_updating:
            self.update_tf_tree_async()

    def update_tf_tree_async(self):
        """OPTIMIZED: Async update to prevent UI freezing"""
        if self.is_updating:
            return  # Skip if already updating
            
        self.is_updating = True
        self.status_label.setText("Updating TF tree...")
        
        # Start background thread for TF data collection
        if self.tf_update_thread and self.tf_update_thread.is_alive():
            return  # Previous thread still running
            
        self.tf_update_thread = threading.Thread(target=self._update_tf_data_background, daemon=True)
        self.tf_update_thread.start()

    def _update_tf_data_background(self):
        """Background thread function - runs TF collection without blocking UI"""
        try:
            # OPTIMIZED: Quick check first, then detailed if needed
            live_frames = self._get_frames_quick()
            
            # Use QTimer to safely update UI from background thread
            QTimer.singleShot(0, lambda: self._update_ui_with_data(live_frames))
            
        except Exception as e:
            print(f"Background TF update error: {e}")
            QTimer.singleShot(0, lambda: self._update_finished_with_error(str(e)))

    def _update_ui_with_data(self, live_frames):
        """Update UI with collected data - runs on main thread"""
        try:
            # Combine with app-created frames
            combined_frames = {**live_frames, **self.active_frames}
            
            # Update the tree widget
            self.tree_widget.update_tree(combined_frames)
            
            # Update status
            self.update_active_status_with_data(live_frames)
            
            total_frames = len(combined_frames)
            self.status_label.setText(f"Updated - {total_frames} total frames")
            
        except Exception as e:
            self.status_label.setText(f"UI update error: {str(e)[:30]}...")
        finally:
            self.is_updating = False

    def _update_finished_with_error(self, error_msg):
        """Handle update error on main thread"""
        self.status_label.setText(f"Update failed: {error_msg[:30]}...")
        self.is_updating = False

    def _get_frames_quick(self):
        """OPTIMIZED: Quick TF frame detection with timeouts"""
        frames = {}
        
        try:
            # Quick topic list check with short timeout
            result = subprocess.run(['ros2', 'topic', 'list'], 
                                  capture_output=True, text=True, timeout=1)
            
            if result.returncode == 0:
                topics = result.stdout.strip().split('\n')
                tf_topics = [t for t in topics if t in ['/tf', '/tf_static']]
                
                # Only try to get data if tf topics exist
                if tf_topics:
                    # Try quick tf data fetch with very short timeout
                    try:
                        for topic in tf_topics[:1]:  # Only check first topic to save time
                            tf_result = subprocess.run(['ros2', 'topic', 'echo', topic, '--once'], 
                                                     capture_output=True, text=True, timeout=1)
                            
                            if tf_result.returncode == 0 and tf_result.stdout:
                                topic_frames = self._parse_tf_simple(tf_result.stdout)
                                frames.update(topic_frames)
                                break  # Got some data, that's enough for now
                                
                    except subprocess.TimeoutExpired:
                        pass  # Timeout is expected, continue
                        
        except Exception:
            pass  # Ignore all errors in background
            
        return frames

    def _parse_tf_simple(self, tf_output):
        """OPTIMIZED: Simplified TF parsing - faster but less thorough"""
        frames = {}
        try:
            lines = tf_output.split('\n')
            parent_frame = None
            child_frame = None
            
            # Simple line-by-line parsing
            for line in lines:
                line = line.strip()
                
                if 'frame_id:' in line and not parent_frame:
                    frame_id = line.split('frame_id:')[-1].strip().strip("'\"")
                    if frame_id and len(frame_id) < 50:  # Sanity check
                        parent_frame = frame_id
                        
                elif 'child_frame_id:' in line:
                    child_id = line.split('child_frame_id:')[-1].strip().strip("'\"")
                    if child_id and len(child_id) < 50:  # Sanity check
                        child_frame = child_id
                        
                    # If we have both, add the frame
                    if child_frame and parent_frame:
                        frames[child_frame] = {
                            'parent_frame': parent_frame,
                            'type': 'live_tf',
                            'x': 0.0, 'y': 0.0, 'z': 0.0,
                            'roll': 0.0, 'pitch': 0.0, 'yaw': 0.0
                        }
                        # Reset for next transform
                        parent_frame = None
                        child_frame = None
                        
                # Limit parsing to prevent getting stuck
                if len(frames) > 20:  # Max 20 frames to prevent overload
                    break
                    
        except Exception:
            pass  # Ignore parsing errors
            
        return frames

    def update_active_status_with_data(self, live_frames):
        """Update status with provided data"""
        app_frames = len(self.active_frames)
        live_count = len(live_frames)
        total_frames = live_count + app_frames
        
        if total_frames == 0:
            self.active_status_label.setText("No TF frames detected")
            self.active_status_label.setStyleSheet("color: #ff6b4a; font-weight: bold; padding: 10px; background-color: #353535; border-radius: 5px; font-size: 12px;")
        else:
            # Show counts only to avoid UI lag from long names
            self.active_status_label.setText(f"TF Frames: {live_count} live, {app_frames} app-created (Total: {total_frames})")
            self.active_status_label.setStyleSheet("color: #4a9eff; font-weight: bold; padding: 10px; background-color: #353535; border-radius: 5px; font-size: 12px;")

    def add_new_tf_widget(self):
        """Add a new TF frame creation widget"""
        tf_widget = TFFrameWidget(self)
        self.tf_container_layout.addWidget(tf_widget)
        self.frame_widgets.append(tf_widget)
        
        # Connect signals
        tf_widget.frame_activated.connect(self.on_frame_activated)
        tf_widget.frame_updated.connect(self.on_frame_updated)
        tf_widget.frame_deactivated.connect(self.on_frame_deactivated)
        tf_widget.delete_requested.connect(self.delete_tf_widget)
        
        self.creator_status_label.setText(f"Added TF creator ({len(self.frame_widgets)} total)")
        
        return tf_widget

    def delete_tf_widget(self, tf_widget):
        """Delete a TF frame widget"""
        if tf_widget in self.frame_widgets:
            if tf_widget.frame_active:
                tf_widget.deactivate_frame()
            
            self.tf_container_layout.removeWidget(tf_widget)
            self.frame_widgets.remove(tf_widget)
            tf_widget.deleteLater()
            
            self.creator_status_label.setText(f"TF widget deleted ({len(self.frame_widgets)} remaining)")
            
            if len(self.frame_widgets) == 0:
                self.add_new_tf_widget()

    def on_frame_activated(self, frame_name, frame_info):
        """Handle when a frame is activated"""
        self.active_frames[frame_name] = frame_info
        
        if len([w for w in self.frame_widgets if not w.frame_active]) == 0:
            self.add_new_tf_widget()
            
        # Quick update without full refresh
        self.tree_widget.update_tree({**self.live_tf_data, **self.active_frames})
        self.creator_status_label.setText(f"Frame '{frame_name}' activated")

    def on_frame_updated(self, frame_name, frame_info):
        """Handle when a frame is updated"""
        if frame_name in self.active_frames:
            old_info = self.active_frames[frame_name]
            if 'process' in old_info and old_info['process']:
                self.stop_frame_process(old_info['process'])
            
            try:
                cmd = [
                    'ros2', 'run', 'tf2_ros', 'static_transform_publisher',
                    str(frame_info['x']), str(frame_info['y']), str(frame_info['z']),
                    str(frame_info['roll']), str(frame_info['pitch']), str(frame_info['yaw']),
                    frame_info['parent_frame'], frame_name
                ]
                
                process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                frame_info['process'] = process
                self.active_frames[frame_name] = frame_info
                
                self.status_label.setText(f"Frame '{frame_name}' updated")
                self.creator_status_label.setText(f"Frame '{frame_name}' updated")
                
            except Exception as e:
                self.status_label.setText(f"Error updating frame: {str(e)[:30]}...")
                self.creator_status_label.setText(f"Error updating frame")

    def on_frame_deactivated(self, frame_name):
        """Handle when a frame is deactivated"""
        if frame_name in self.active_frames:
            frame_info = self.active_frames[frame_name]
            if 'process' in frame_info and frame_info['process']:
                self.stop_frame_process(frame_info['process'])
            
            del self.active_frames[frame_name]
            
            self.status_label.setText(f"Frame '{frame_name}' stopped")
            self.creator_status_label.setText(f"Frame '{frame_name}' stopped")

    def stop_frame_process(self, process):
        """Stop a frame process"""
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=1)  # Shorter timeout
            except subprocess.TimeoutExpired:
                process.kill()

    def stop_all_frames(self):
        """Stop all app-created frames"""
        for tf_widget in self.frame_widgets:
            if tf_widget.frame_active:
                tf_widget.deactivate_frame()
        
        self.active_frames.clear()
        self.status_label.setText("All app frames stopped")
        self.creator_status_label.setText("All app frames stopped")

    def generate_pdf(self):
        """Generate PDF of TF tree"""
        self.status_label.setText("Generating TF tree PDF...")
        self.tf_thread = TFTreeThread()
        self.tf_thread.finished.connect(self.on_tf_tree_generated)
        self.tf_thread.error.connect(self.on_tf_tree_error)
        self.tf_thread.pdf_generated.connect(self.on_pdf_generated)
        self.tf_thread.start()

    def launch_rqt_graph(self):
        """Launch the rqt_graph tool in a separate process."""
        try:
            subprocess.Popen(["rqt_graph"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.status_label.setText("rqt_graph launched")
        except FileNotFoundError:
            self.status_label.setText("rqt_graph not found")

    def on_tf_tree_generated(self, html_content):
        self.status_label.setText("TF tree generated successfully")

    def on_tf_tree_error(self, error_msg):
        self.status_label.setText(f"TF tree error: {error_msg[:30]}...")

    def on_pdf_generated(self, pdf_path):
        """Open the generated PDF."""
        try:
            if sys.platform.startswith("linux"):
                subprocess.run(["xdg-open", pdf_path])
            elif sys.platform.startswith("win"):
                os.startfile(pdf_path)
            elif sys.platform.startswith("darwin"):
                subprocess.run(["open", pdf_path])
            self.status_label.setText("PDF opened successfully")
        except Exception as e:
            self.status_label.setText("PDF generated")
    
    def closeEvent(self, event):
        """Clean up when widget is closed"""
        # Stop timers first
        if hasattr(self, 'tf_tree_timer'):
            self.tf_tree_timer.stop()
            
        # Stop background threads
        self.is_updating = False
        if self.tf_update_thread and self.tf_update_thread.is_alive():
            # Give thread time to finish
            QTimer.singleShot(100, lambda: None)
            
        # Stop processes
        self.stop_all_frames()
        event.accept()


    def _get_frames_comprehensive(self):
        """Comprehensive TF frame detection - gets all frames like PDF"""
        frames = {}
        
        try:
            # Get all TF topics
            result = subprocess.run(['ros2', 'topic', 'list'], 
                                capture_output=True, text=True, timeout=3)
            
            if result.returncode == 0:
                topics = result.stdout.strip().split('\n')
                tf_topics = [t for t in topics if t in ['/tf', '/tf_static']]
                
                # Process all TF topics, not just the first one
                for topic in tf_topics:
                    try:
                        # Get more data with longer timeout
                        tf_result = subprocess.run([
                            'ros2', 'topic', 'echo', topic, 
                            '--once', '--no-arr', '--full-length'
                        ], capture_output=True, text=True, timeout=5)
                        
                        if tf_result.returncode == 0 and tf_result.stdout:
                            topic_frames = self._parse_tf_comprehensive(tf_result.stdout)
                            frames.update(topic_frames)
                            
                    except subprocess.TimeoutExpired:
                        continue
                        
                # Also try tf2_tools to get complete frame list
                try:
                    tf2_result = subprocess.run([
                        'ros2', 'run', 'tf2_ros', 'tf2_echo', 
                        '--all-frames-as-yaml'
                    ], capture_output=True, text=True, timeout=3)
                    
                    if tf2_result.returncode == 0:
                        yaml_frames = self._parse_tf2_echo_yaml(tf2_result.stdout)
                        frames.update(yaml_frames)
                        
                except:
                    pass
                    
        except Exception as e:
            print(f"Comprehensive TF fetch error: {e}")
            
        return frames



    def _parse_tf_comprehensive(self, tf_output):
        """Comprehensive TF parsing - handles all transform types"""
        frames = {}
        
        try:
            # Split into individual transform messages
            transforms = tf_output.split('---')
            
            for transform in transforms:
                if not transform.strip():
                    continue
                    
                parent_frame = None
                child_frame = None
                translation = {'x': 0.0, 'y': 0.0, 'z': 0.0}
                rotation = {'x': 0.0, 'y': 0.0, 'z': 0.0, 'w': 1.0}
                
                lines = transform.split('\n')
                current_section = None
                
                for line in lines:
                    line = line.strip()
                    
                    # Detect sections
                    if 'header:' in line:
                        current_section = 'header'
                    elif 'transform:' in line:
                        current_section = 'transform'
                    elif 'translation:' in line:
                        current_section = 'translation'
                    elif 'rotation:' in line:
                        current_section = 'rotation'
                    
                    # Parse frame IDs
                    if 'frame_id:' in line:
                        frame_id = line.split('frame_id:')[-1].strip().strip("'\"")
                        if frame_id and len(frame_id) < 100:
                            parent_frame = frame_id
                            
                    elif 'child_frame_id:' in line:
                        child_id = line.split('child_frame_id:')[-1].strip().strip("'\"")
                        if child_id and len(child_id) < 100:
                            child_frame = child_id
                    
                    # Parse translation
                    elif current_section == 'translation':
                        if 'x:' in line:
                            try:
                                translation['x'] = float(line.split('x:')[-1].strip())
                            except:
                                pass
                        elif 'y:' in line:
                            try:
                                translation['y'] = float(line.split('y:')[-1].strip())
                            except:
                                pass
                        elif 'z:' in line:
                            try:
                                translation['z'] = float(line.split('z:')[-1].strip())
                            except:
                                pass
                    
                    # Parse rotation (quaternion)
                    elif current_section == 'rotation':
                        if 'x:' in line:
                            try:
                                rotation['x'] = float(line.split('x:')[-1].strip())
                            except:
                                pass
                        elif 'y:' in line:
                            try:
                                rotation['y'] = float(line.split('y:')[-1].strip())
                            except:
                                pass
                        elif 'z:' in line:
                            try:
                                rotation['z'] = float(line.split('z:')[-1].strip())
                            except:
                                pass
                        elif 'w:' in line:
                            try:
                                rotation['w'] = float(line.split('w:')[-1].strip())
                            except:
                                pass
                
                # Add frame if we have both parent and child
                if child_frame and parent_frame:
                    # Convert quaternion to euler angles
                    roll, pitch, yaw = self._quaternion_to_euler(
                        rotation['x'], rotation['y'], rotation['z'], rotation['w']
                    )
                    
                    frames[child_frame] = {
                        'parent_frame': parent_frame,
                        'type': 'live_tf',
                        'x': translation['x'],
                        'y': translation['y'], 
                        'z': translation['z'],
                        'roll': roll,
                        'pitch': pitch,
                        'yaw': yaw
                    }
                    
        except Exception as e:
            print(f"TF parsing error: {e}")
            
        return frames



    def _parse_tf2_echo_yaml(self, yaml_output):
        """Parse tf2_echo YAML output for frame relationships"""
        frames = {}
        try:
            import re
            
            # Extract frame relationships from YAML-like output
            frame_pattern = r'(\w+)\s*->\s*(\w+)'
            matches = re.findall(frame_pattern, yaml_output)
            
            for parent, child in matches:
                if child not in frames:
                    frames[child] = {
                        'parent_frame': parent,
                        'type': 'live_tf',
                        'x': 0.0, 'y': 0.0, 'z': 0.0,
                        'roll': 0.0, 'pitch': 0.0, 'yaw': 0.0
                    }
                    
        except Exception:
            pass
            
        return frames



    def _quaternion_to_euler(self, x, y, z, w):
        """Convert quaternion to euler angles (roll, pitch, yaw)"""
        import math
        
        try:
            # Roll (x-axis rotation)
            sinr_cosp = 2 * (w * x + y * z)
            cosr_cosp = 1 - 2 * (x * x + y * y)
            roll = math.atan2(sinr_cosp, cosr_cosp)
            
            # Pitch (y-axis rotation)
            sinp = 2 * (w * y - z * x)
            if abs(sinp) >= 1:
                pitch = math.copysign(math.pi / 2, sinp)
            else:
                pitch = math.asin(sinp)
            
            # Yaw (z-axis rotation)
            siny_cosp = 2 * (w * z + x * y)
            cosy_cosp = 1 - 2 * (y * y + z * z)
            yaw = math.atan2(siny_cosp, cosy_cosp)
            
            return roll, pitch, yaw
            
        except:
            return 0.0, 0.0, 0.0

    # Update the async method to use comprehensive parsing

    def update_tf_tree_async(self):
        """Updated async method using comprehensive parsing"""
        if self.is_updating:
            return
            
        self.is_updating = True
        self.status_label.setText("Scanning all TF frames...")
        
        if self.tf_update_thread and self.tf_update_thread.is_alive():
            return
            
        self.tf_update_thread = threading.Thread(target=self._update_tf_comprehensive_background, daemon=True)
        self.tf_update_thread.start()



    def _update_tf_comprehensive_background(self):
        """Background comprehensive TF data collection"""
        try:
            # Use comprehensive method instead of quick
            live_frames = self._get_frames_comprehensive()
            
            QTimer.singleShot(0, lambda: self._update_ui_with_data(live_frames))
            
        except Exception as e:
            print(f"Comprehensive TF update error: {e}")
            QTimer.singleShot(0, lambda: self._update_finished_with_error(str(e)))








# Simplified TF Frame Widget (keeping same interface)
class TFFrameWidget(QWidget):
    """Compact TF frame creation widget - same as before"""
    
    frame_activated = pyqtSignal(str, dict)
    frame_updated = pyqtSignal(str, dict)    
    frame_deactivated = pyqtSignal(str)
    delete_requested = pyqtSignal(object)
    
    def __init__(self, parent=None):
        super().__init__()
        self.parent = parent
        self.frame_active = False
        self.current_frame_name = ""
        self.current_process = None
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)
        
        # Frame names row
        names_layout = QHBoxLayout()
        names_layout.addWidget(QLabel("Child:"))
        
        self.frame_name_edit = QLineEdit()
        self.frame_name_edit.setPlaceholderText("frame_name")
        self.frame_name_edit.textChanged.connect(self.validate_inputs)
        self.frame_name_edit.setMinimumHeight(25)
        names_layout.addWidget(self.frame_name_edit)
        
        names_layout.addWidget(QLabel("Parent:"))
        self.parent_frame_edit = QLineEdit()
        self.parent_frame_edit.setPlaceholderText("parent_frame")
        self.parent_frame_edit.textChanged.connect(self.validate_inputs)
        self.parent_frame_edit.setMinimumHeight(25)
        names_layout.addWidget(self.parent_frame_edit)
        
        layout.addLayout(names_layout)
        
        # Translation row
        trans_layout = QHBoxLayout()
        trans_layout.addWidget(QLabel("Pos:"))
        
        self.x_spinbox = QDoubleSpinBox()
        self.x_spinbox.setRange(-100.0, 100.0)
        self.x_spinbox.setValue(0.0)
        self.x_spinbox.setDecimals(2)
        self.x_spinbox.setMinimumHeight(25)
        self.x_spinbox.setMaximumWidth(60)
        self.x_spinbox.setPrefix("X:")
        trans_layout.addWidget(self.x_spinbox)
        
        self.y_spinbox = QDoubleSpinBox()
        self.y_spinbox.setRange(-100.0, 100.0)
        self.y_spinbox.setValue(0.0)
        self.y_spinbox.setDecimals(2)
        self.y_spinbox.setMinimumHeight(25)
        self.y_spinbox.setMaximumWidth(60)
        self.y_spinbox.setPrefix("Y:")
        trans_layout.addWidget(self.y_spinbox)
        
        self.z_spinbox = QDoubleSpinBox()
        self.z_spinbox.setRange(-100.0, 100.0)
        self.z_spinbox.setValue(0.0)
        self.z_spinbox.setDecimals(2)
        self.z_spinbox.setMinimumHeight(25)
        self.z_spinbox.setMaximumWidth(60)
        self.z_spinbox.setPrefix("Z:")
        trans_layout.addWidget(self.z_spinbox)
        
        trans_layout.addStretch()
        layout.addLayout(trans_layout)
        
        # Rotation row
        rot_layout = QHBoxLayout()
        rot_layout.addWidget(QLabel("Rot:"))
        
        self.roll_spinbox = QDoubleSpinBox()
        self.roll_spinbox.setRange(-3.14, 3.14)
        self.roll_spinbox.setValue(0.0)
        self.roll_spinbox.setDecimals(2)
        self.roll_spinbox.setMinimumHeight(25)
        self.roll_spinbox.setMaximumWidth(60)
        self.roll_spinbox.setPrefix("R:")
        rot_layout.addWidget(self.roll_spinbox)
        
        self.pitch_spinbox = QDoubleSpinBox()
        self.pitch_spinbox.setRange(-3.14, 3.14)
        self.pitch_spinbox.setValue(0.0)
        self.pitch_spinbox.setDecimals(2)
        self.pitch_spinbox.setMinimumHeight(25)
        self.pitch_spinbox.setMaximumWidth(60)
        self.pitch_spinbox.setPrefix("P:")
        rot_layout.addWidget(self.pitch_spinbox)
        
        self.yaw_spinbox = QDoubleSpinBox()
        self.yaw_spinbox.setRange(-3.14, 3.14)
        self.yaw_spinbox.setValue(0.0)
        self.yaw_spinbox.setDecimals(2)
        self.yaw_spinbox.setMinimumHeight(25)
        self.yaw_spinbox.setMaximumWidth(60)
        self.yaw_spinbox.setPrefix("Y:")
        rot_layout.addWidget(self.yaw_spinbox)
        
        rot_layout.addStretch()
        layout.addLayout(rot_layout)
        
        # Action buttons row
        action_layout = QHBoxLayout()
        
        self.action_btn = QPushButton("Activate")
        self.action_btn.clicked.connect(self.toggle_frame)
        self.action_btn.setEnabled(False)
        self.action_btn.setMinimumHeight(25)
        self.action_btn.setMaximumWidth(100)
        action_layout.addWidget(self.action_btn)
        
        self.delete_btn = QPushButton("Del")
        self.delete_btn.clicked.connect(self.delete_self)
        self.delete_btn.setStyleSheet("background-color: #ff4444; color: white; font-weight: bold;")
        self.delete_btn.setMinimumHeight(25)
        self.delete_btn.setMaximumWidth(40)
        action_layout.addWidget(self.delete_btn)
        
        layout.addLayout(action_layout)
        
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        separator.setStyleSheet("background-color: #555555; margin: 2px; height: 1px;")
        layout.addWidget(separator)
        
        self.setLayout(layout)
        self.setMinimumHeight(120)
        self.setMaximumWidth(380)

    def validate_inputs(self):
        frame_name = self.frame_name_edit.text().strip()
        parent_frame = self.parent_frame_edit.text().strip()
        is_valid = bool(frame_name and parent_frame)
        
        if self.frame_active:
            self.action_btn.setText("Deactivate")
            self.action_btn.setStyleSheet("background-color: #ff4444; color: white; font-weight: bold;")
            self.action_btn.setEnabled(True)
            self.setStyleSheet("background-color: rgba(74, 158, 255, 0.1); border: 2px solid #4a9eff; border-radius: 5px;")
        else:
            self.action_btn.setText("Activate")
            self.action_btn.setStyleSheet("")
            self.action_btn.setEnabled(is_valid)
            self.setStyleSheet("border: 1px solid #555555; border-radius: 5px;")

    def delete_self(self):
        self.delete_requested.emit(self)

    def toggle_frame(self):
        if self.frame_active:
            self.deactivate_frame()
        else:
            self.activate_frame()

    def activate_frame(self):
        frame_name = self.frame_name_edit.text().strip()
        parent_frame = self.parent_frame_edit.text().strip()
        
        if not frame_name or not parent_frame:
            return
        
        try:
            cmd = [
                'ros2', 'run', 'tf2_ros', 'static_transform_publisher',
                str(self.x_spinbox.value()), str(self.y_spinbox.value()), str(self.z_spinbox.value()),
                str(self.roll_spinbox.value()), str(self.pitch_spinbox.value()), str(self.yaw_spinbox.value()),
                parent_frame, frame_name
            ]
            
            self.current_process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            frame_info = {
                'process': self.current_process,
                'parent_frame': parent_frame,
                'x': self.x_spinbox.value(),
                'y': self.y_spinbox.value(),
                'z': self.z_spinbox.value(),
                'roll': self.roll_spinbox.value(),
                'pitch': self.pitch_spinbox.value(),
                'yaw': self.yaw_spinbox.value()
            }
            
            self.frame_active = True
            self.current_frame_name = frame_name
            self.validate_inputs()
            self.frame_activated.emit(frame_name, frame_info)
            
        except Exception as e:
            print(f"Failed to activate frame: {e}")

    def deactivate_frame(self):
        if self.frame_active:
            self.frame_deactivated.emit(self.current_frame_name)
            self.frame_active = False
            self.current_frame_name = ""
            self.current_process = None
            self.validate_inputs()


class OptimizedTFTreeVisualizationWidget(QWidget):
    """OPTIMIZED tree visualization widget with performance improvements"""
    
    def __init__(self):
        super().__init__()
        self.tree_data = {}
        self.calculated_width = 1200
        self.calculated_height = 800
        self.last_paint_time = 0
        self.paint_throttle = 100  # Min 100ms between repaints
        self.setMinimumSize(600, 400)  # Smaller minimum size
        
    def update_tree(self, combined_frames):
        # Throttle updates to prevent excessive repainting
        current_time = time.time() * 1000
        if current_time - self.last_paint_time < self.paint_throttle:
            return
            
        self.tree_data = combined_frames
        self.calculate_required_size()
        self.last_paint_time = current_time
        self.update()
    
    def calculate_required_size(self):
        if not self.tree_data:
            self.calculated_width = 800
            self.calculated_height = 600
        else:
            # Limit size to prevent performance issues
            num_nodes = min(len(self.tree_data), 15)  # Cap at 15 nodes for performance
            base_width = max(800, num_nodes * 150)   # Smaller spacing
            base_height = max(600, num_nodes * 100)   # Smaller height
            
            self.calculated_width = min(base_width, 2000)   # Lower max width
            self.calculated_height = min(base_height, 1500) # Lower max height
            
        self.setMinimumSize(self.calculated_width, self.calculated_height)
        
    def sizeHint(self):
        return QSize(self.calculated_width, self.calculated_height)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Fill background
        painter.fillRect(self.rect(), QColor(43, 43, 43))
        
        if not self.tree_data:
            # Simple placeholder
            painter.setPen(QColor(200, 200, 200))
            painter.setFont(QFont("Arial", 14))
            painter.drawText(self.rect(), Qt.AlignCenter, "No TF Frames Active\n\nCreate frames on left or start ROS nodes")
            return
        
        # Limit frames to prevent overload
        limited_data = dict(list(self.tree_data.items())[:15])  # Only show first 15 frames
        
        # Build parent-child relationships
        parent_children = {}
        for frame_name, info in limited_data.items():
            parent = info.get('parent_frame', 'world')
            if parent not in parent_children:
                parent_children[parent] = []
            parent_children[parent].append((frame_name, info))
        
        # Find root nodes
        all_nodes = set(parent_children.keys())
        for children in parent_children.values():
            for child, _ in children:
                all_nodes.add(child)
        
        root_nodes = set()
        for node in all_nodes:
            is_child = any(child == node for children in parent_children.values() for child, _ in children)
            if not is_child:
                root_nodes.add(node)
        
        if not root_nodes:
            root_nodes = {'world'}
        
        # Simplified layout with smaller spacing
        level_height = 100
        x_spacing = 180
        
        # Draw trees with simplified rendering
        y_start = 60
        current_y = y_start
        
        for root in sorted(list(root_nodes)[:3]):  # Max 3 root trees
            start_x = self.width() // 2
            current_y = self.draw_simple_tree(painter, root, parent_children, start_x, current_y, x_spacing, level_height, 0)
            current_y += 50
    
    def draw_simple_tree(self, painter, node, parent_children, x, y, x_spacing, level_height, depth):
        """Simplified tree drawing for better performance"""
        
        # Determine colors - simplified
        if depth == 0:
            node_color = QColor(74, 158, 255)  # Blue for root
        elif node in self.tree_data and 'process' in self.tree_data[node]:
            node_color = QColor(46, 204, 113)  # Green for app-created
        else:
            node_color = QColor(255, 107, 74)  # Orange for live
            
        # Draw simplified node
        node_width = 120
        node_height = 30
        node_rect = QRect(x - node_width//2, y - node_height//2, node_width, node_height)
        
        painter.setBrush(node_color)
        painter.setPen(QPen(QColor(255, 255, 255), 1))
        painter.drawRoundedRect(node_rect, 5, 5)
        
        # Simple node text
        painter.setPen(QColor(255, 255, 255))
        painter.setFont(QFont("Arial", 9))
        
        display_name = 'world' if node == 'world' else node
        if len(display_name) > 12:  # Truncate long names
            display_name = display_name[:12] + "..."
            
        painter.drawText(node_rect, Qt.AlignCenter, display_name)
        
        # Draw children (simplified)
        if node in parent_children:
            children = parent_children[node][:5]  # Max 5 children to prevent overload
            
            if len(children) == 1:
                child_x = x
                child_y = y + level_height
                child, info = children[0]
                
                # Simple line
                painter.setPen(QPen(QColor(120, 120, 120), 2))
                painter.drawLine(x, y + node_height//2, child_x, child_y - node_height//2)
                
                return self.draw_simple_tree(painter, child, parent_children, child_x, child_y, x_spacing, level_height, depth + 1)
            else:
                # Multiple children - simplified spacing
                total_width = (len(children) - 1) * x_spacing
                start_x = x - total_width // 2
                child_y = y + level_height
                
                for i, (child, info) in enumerate(children):
                    child_x = start_x + i * x_spacing
                    
                    # Simple connecting line
                    painter.setPen(QPen(QColor(120, 120, 120), 2))
                    painter.drawLine(x, y + node_height//2, child_x, child_y - node_height//2)
                    
                    # Draw child (limit recursion depth)
                    if depth < 4:  # Max 4 levels deep
                        self.draw_simple_tree(painter, child, parent_children, child_x, child_y, x_spacing, level_height, depth + 1)
                
                return child_y + level_height
        
        return y + level_height



class TFTreeThread(QThread):
    """Thread that runs tf2_tools view_frames - simplified"""
    finished = pyqtSignal(str)
    error = pyqtSignal(str)
    pdf_generated = pyqtSignal(str)

    def run(self):
        try:
            original_dir = os.getcwd()
            temp_dir = tempfile.mkdtemp()
            os.chdir(temp_dir)

            # Shorter timeout to prevent hanging
            process = subprocess.run(
                ["ros2", "run", "tf2_tools", "view_frames"],
                capture_output=True, text=True, timeout=10
            )

            pdf_files = [f for f in os.listdir(".") if f.endswith(".pdf")]
            if pdf_files:
                self.pdf_generated.emit(os.path.join(temp_dir, pdf_files[0]))

            self.finished.emit("TF tree generation completed")

        except subprocess.TimeoutExpired:
            self.error.emit("TF tree generation timed out")
        except FileNotFoundError:
            self.error.emit("tf2_tools not found")
        except Exception as e:
            self.error.emit(str(e))
        finally:
            try:
                os.chdir(original_dir)
            except:
                pass


# -------------------------
# Enhanced TF Tree methods - replace in your TFTreeWidget class


# Enhanced OptimizedTFTreeVisualizationWidget - remove limitations
class ComprehensiveTFTreeVisualizationWidget(QWidget):
    """Comprehensive tree visualization that shows ALL frames"""
    
    def __init__(self):
        super().__init__()
        self.tree_data = {}
        self.calculated_width = 1200
        self.calculated_height = 800
        self.setMinimumSize(800, 600)
        
    def update_tree(self, combined_frames):
        self.tree_data = combined_frames
        self.calculate_required_size()
        self.update()
    
    def calculate_required_size(self):
        if not self.tree_data:
            self.calculated_width = 1200
            self.calculated_height = 800
        else:
            # Don't limit the number of nodes - show all
            num_nodes = len(self.tree_data)
            base_width = max(1200, num_nodes * 200)
            base_height = max(800, num_nodes * 150)
            
            # Increase maximum sizes to accommodate all frames
            self.calculated_width = min(base_width, 4000)
            self.calculated_height = min(base_height, 3000)
            
        self.setMinimumSize(self.calculated_width, self.calculated_height)
        
    def sizeHint(self):
        return QSize(self.calculated_width, self.calculated_height)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        painter.fillRect(self.rect(), QColor(43, 43, 43))
        
        if not self.tree_data:
            painter.setPen(QColor(200, 200, 200))
            painter.setFont(QFont("Arial", 16))
            painter.drawText(self.rect(), Qt.AlignCenter, 
                           "No TF Frames Detected\n\nCreate frames or start ROS nodes")
            return
        
        # Show ALL frames - don't limit
        parent_children = {}
        for frame_name, info in self.tree_data.items():
            parent = info.get('parent_frame', 'world')
            if parent not in parent_children:
                parent_children[parent] = []
            parent_children[parent].append((frame_name, info))
        
        # Find all nodes and roots
        all_nodes = set(parent_children.keys())
        for children in parent_children.values():
            for child, _ in children:
                all_nodes.add(child)
        
        root_nodes = set()
        for node in all_nodes:
            is_child = any(child == node for children in parent_children.values() 
                          for child, _ in children)
            if not is_child:
                root_nodes.add(node)
        
        if not root_nodes:
            root_nodes = {'world'}
        
        # Dynamic layout based on actual tree structure
        max_depth = self._calculate_max_depth(parent_children, list(root_nodes)[0] if root_nodes else 'world')
        level_height = max(100, self.height() // (max_depth + 1))
        x_spacing = max(150, self.width() // max(len(all_nodes), 1))
        
        # Draw all trees
        y_start = 80
        current_y = y_start
        
        for root in sorted(root_nodes):
            tree_width = self._calculate_tree_width(parent_children, root, x_spacing)
            start_x = max(tree_width // 2, self.width() // 2)
            
            current_y = self._draw_complete_tree(painter, root, parent_children, 
                                               start_x, current_y, x_spacing, level_height, 0)
            current_y += level_height // 2
    
    def _calculate_max_depth(self, parent_children, root, depth=0):
        """Calculate maximum depth of tree"""
        if root not in parent_children:
            return depth
        
        max_child_depth = depth
        for child, _ in parent_children[root]:
            child_depth = self._calculate_max_depth(parent_children, child, depth + 1)
            max_child_depth = max(max_child_depth, child_depth)
        
        return max_child_depth
    
    def _calculate_tree_width(self, parent_children, node, x_spacing):
        """Calculate required width for tree"""
        if node not in parent_children:
            return x_spacing
        
        total_width = 0
        for child, _ in parent_children[node]:
            child_width = self._calculate_tree_width(parent_children, child, x_spacing)
            total_width += child_width
        
        return max(x_spacing, total_width)
    
    def _draw_complete_tree(self, painter, node, parent_children, x, y, x_spacing, level_height, depth):
        """Draw complete tree without limitations"""
        
        # Node colors based on type
        is_live = node in self.tree_data and self.tree_data[node].get('type') == 'live_tf'
        is_app_created = node in self.tree_data and 'process' in self.tree_data[node]
        
        if depth == 0:
            node_color = QColor(74, 158, 255)  # Root - blue
        elif is_app_created:
            node_color = QColor(46, 204, 113)  # App created - green
        elif is_live:
            node_color = QColor(255, 107, 74)  # Live TF - orange
        else:
            node_color = QColor(155, 89, 182)  # Other - purple
            
        # Draw node
        node_width = 140
        node_height = 35
        node_rect = QRect(x - node_width//2, y - node_height//2, node_width, node_height)
        
        painter.setBrush(node_color)
        painter.setPen(QPen(QColor(255, 255, 255), 2))
        painter.drawRoundedRect(node_rect, 8, 8)
        
        # Node text
        painter.setPen(QColor(255, 255, 255))
        painter.setFont(QFont("Arial", 9, QFont.Bold))
        
        display_name = node
        if len(display_name) > 15:  # Truncate very long names
            display_name = display_name[:15] + "..."
            
        painter.drawText(node_rect, Qt.AlignCenter, display_name)
        
        # Draw children - show ALL children
        if node in parent_children:
            children = parent_children[node]
            
            if len(children) == 1:
                child_x = x
                child_y = y + level_height
                child, info = children[0]
                
                painter.setPen(QPen(QColor(120, 120, 120), 2))
                painter.drawLine(x, y + node_height//2, child_x, child_y - node_height//2)
                
                return self._draw_complete_tree(painter, child, parent_children, 
                                              child_x, child_y, x_spacing, level_height, depth + 1)
            else:
                total_width = (len(children) - 1) * x_spacing
                start_x = x - total_width // 2
                child_y = y + level_height
                
                max_child_y = child_y
                
                for i, (child, info) in enumerate(children):
                    child_x = start_x + i * x_spacing
                    
                    painter.setPen(QPen(QColor(120, 120, 120), 2))
                    painter.drawLine(x, y + node_height//2, child_x, child_y - node_height//2)
                    
                    child_max_y = self._draw_complete_tree(painter, child, parent_children, 
                                                         child_x, child_y, x_spacing, level_height, depth + 1)
                    max_child_y = max(max_child_y, child_max_y)
                
                return max_child_y
        
        return y + level_height
    
