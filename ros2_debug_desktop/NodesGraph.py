# NodesGraph.py
from imports import *

class GraphVisualizationWidget(QWidget):
    """Widget for embedding ROS graph visualization with smooth refresh"""

    def __init__(self, ros_collector):
        super().__init__()
        self.ros_collector = ros_collector
        self.is_closing = False
        self.is_refreshing = False
        self.pending_scroll_position = 0
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()

        # ---- Controls ----
        controls = QHBoxLayout()
        controls.setSpacing(10)

        refresh_btn = QPushButton("🔄 Refresh Graph")
        refresh_btn.setMinimumWidth(130)
        refresh_btn.clicked.connect(self.refresh_graph)
        controls.addWidget(refresh_btn)

        auto_refresh_cb = QCheckBox("Auto Refresh")
        auto_refresh_cb.setChecked(True)
        auto_refresh_cb.toggled.connect(self.toggle_auto_refresh)
        controls.addWidget(auto_refresh_cb)

        controls.addStretch()
        layout.addLayout(controls)

        # ---- Web view ----
        self.web_view = QWebEngineView()
        
        # Connect load finished signal for smoother refresh
        self.web_view.loadFinished.connect(self.on_load_finished)
        
        layout.addWidget(self.web_view)
        self.setLayout(layout)

        # ---- Auto refresh timer ----
        self.auto_refresh_timer = QTimer()
        self.auto_refresh_timer.timeout.connect(self.refresh_graph_smooth)
        self.auto_refresh_timer.start(10000)

        # Initial load with slight delay to ensure widget is ready
        QTimer.singleShot(500, self.refresh_graph)

    def closeEvent(self, event):
        """Handle widget closing"""
        self.is_closing = True
        self.auto_refresh_timer.stop()
        event.accept()

    def toggle_auto_refresh(self, enabled):
        if enabled and not self.is_closing:
            self.auto_refresh_timer.start(10000)
        else:
            self.auto_refresh_timer.stop()

    def refresh_graph_smooth(self):
        """Smooth refresh for auto-refresh timer"""
        if self.is_closing or self.is_refreshing:
            return
            
        # Get current scroll position first
        self.web_view.page().runJavaScript("window.pageYOffset", self.store_scroll_and_refresh)

    def store_scroll_and_refresh(self, scroll_position):
        """Store scroll position and trigger refresh"""
        if self.is_closing:
            return
            
        self.pending_scroll_position = scroll_position or 0
        self.refresh_graph()

    def refresh_graph(self):
        """Manual refresh triggered by button"""
        if self.is_closing or self.is_refreshing:
            return
            
        self.is_refreshing = True
        try:
            html_content = self.generate_graph_html()
            
            # Use setHtml with base URL to ensure proper loading
            self.web_view.setHtml(html_content, QUrl("file:///"))
            
        except Exception as e:
            if not self.is_closing:
                self.show_error(e)
            self.is_refreshing = False

    def on_load_finished(self, success):
        """Called when HTML content finishes loading"""
        self.is_refreshing = False
        
        if success and self.pending_scroll_position > 0:
            # Restore scroll position after content is fully loaded
            QTimer.singleShot(100, self.restore_scroll_position)

    def restore_scroll_position(self):
        """Restore the saved scroll position"""
        if self.is_closing:
            return
            
        script = f"window.scrollTo(0, {self.pending_scroll_position});"
        self.web_view.page().runJavaScript(script)
        
        # Reset pending scroll position
        self.pending_scroll_position = 0

    def show_error(self, e):
        """Show error message in web view"""
        if self.is_closing:
            return
            
        error_html = f"""
        <html>
        <head>
        <style>
        body {{
            background-color: #2b2b2b; 
            color: #ff6b4a;
            font-family: Arial; 
            padding: 20px;
            margin: 0;
        }}
        </style>
        </head>
        <body>
            <h2>❌ Error generating graph</h2>
            <p>{str(e)}</p>
        </body>
        </html>
        """
        self.web_view.setHtml(error_html, QUrl("file:///"))
        self.is_refreshing = False

    def generate_graph_html(self):
        """Generate the graph HTML content"""
        if self.is_closing:
            return ""
            
        try:
            topics_info = self.ros_collector.topics_info
            nodes_info = self.ros_collector.nodes_info

            active_topics = sum(1 for info in topics_info.values()
                                if info['publishers'] > 0)
            total_publishers = sum(info['publishers'] for info in topics_info.values())
            total_subscribers = sum(info['subscribers'] for info in topics_info.values())

            html = f"""
            <!DOCTYPE html>
            <html>
            <head>
            <meta charset="UTF-8">
            <style>
            body {{
                background-color: #2b2b2b;
                color: #ffffff;
                font-family: 'Segoe UI', Arial, sans-serif;
                margin: 0;
                padding: 20px;
                min-height: 100vh;
            }}
            /* 🔥 Dark Thin Scrollbar for QWebEngineView */
            ::-webkit-scrollbar {{
                width: 8px;
            }}
            ::-webkit-scrollbar-track {{
                background: #2b2b2b;
            }}
            ::-webkit-scrollbar-thumb {{
                background: rgba(160,160,160,0.4);
                border-radius: 4px;
            }}
            ::-webkit-scrollbar-thumb:hover {{
                background: rgba(200,200,200,0.7);
            }}

            .container {{ max-width: 100%; margin: 0 auto; }}
            h1 {{ color: #4a9eff; text-align: center; margin-bottom: 20px; font-size: 24px; }}
            .stats-grid {{
                display: grid; 
                grid-template-columns: repeat(auto-fit,minmax(150px,1fr));
                gap: 10px; 
                margin: 15px 0;
            }}
            .stat-card {{
                background: rgba(255,255,255,0.1);
                border: 1px solid #555;
                border-radius: 6px;
                padding: 10px;
                text-align: center;
            }}
            .stat-number {{ font-size: 18px; font-weight: bold; color: #4a9eff; }}
            .stat-label {{ color: #ccc; font-size: 12px; margin-top: 3px; }}
            .section {{
                margin: 20px 0; 
                padding: 15px;
                background-color: rgba(255,255,255,0.05);
                border-radius: 8px;
            }}
            .node {{
                background: linear-gradient(135deg, #4a9eff, #357abd);
                border: 2px solid #4a9eff;
                border-radius: 12px;
                padding: 12px 16px;
                margin: 8px;
                display: inline-block;
                min-width: 140px;
                text-align: center;
                box-shadow: 0 4px 8px rgba(0,0,0,0.3);
                color: white;
                font-weight: bold;
            }}
            .topic {{
                background: linear-gradient(135deg, #ff6b4a, #e55439);
                border: 2px solid #ff6b4a;
                border-radius: 8px;
                padding: 8px 12px;
                margin: 6px;
                display: inline-block;
                min-width: 120px;
                text-align: center;
                font-size: 13px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.3);
                color: white;
                font-weight: 500;
            }}
            
            /* Loading indicator for smoother transitions */
            .loading {{
                display: none;
                text-align: center;
                color: #4a9eff;
                font-size: 16px;
                margin: 20px 0;
            }}
            </style>
            </head>
            <body>
            <div class="container">
                <h1>🌐 ROS 2 System Graph</h1>
                <div class="stats-grid">
                    <div class="stat-card"><div class="stat-number">{len(nodes_info)}</div>
                        <div class="stat-label">Active Nodes</div></div>
                    <div class="stat-card"><div class="stat-number">{len(topics_info)}</div>
                        <div class="stat-label">Total Topics</div></div>
                    <div class="stat-card"><div class="stat-number">{active_topics}</div>
                        <div class="stat-label">Publishing Topics</div></div>
                    <div class="stat-card"><div class="stat-number">{total_publishers}</div>
                        <div class="stat-label">Publishers</div></div>
                </div>
                <div class="section">
                    <h2>📦 Active Nodes</h2>
            """

            if nodes_info:
                for node_name in sorted(nodes_info.keys()):
                    clean_name = node_name.split('/')[-1] if '/' in node_name else node_name
                    html += f'<div class="node">📦 {clean_name}</div>'
            else:
                html += '<p style="color: #888;">No nodes detected</p>'
            html += "</div>"

            # Topics section
            html += '<div class="section"><h2>📡 Active Topics</h2>'
            if topics_info:
                for topic_name, info in topics_info.items():
                    html += (f'<div class="topic">📡 {topic_name}<br>'
                             f'<small>Pub: {info["publishers"]} | '
                             f'Sub: {info["subscribers"]} | '
                             f'{info["rate"]:.1f} Hz</small></div>')
            else:
                html += '<p style="color: #888;">No topics detected</p>'
            html += "</div>"

            html += "</div></body></html>"
            return html
            
        except Exception as e:
            # Return a simple error page if generation fails
            return f"""
            <html>
            <body style="background-color: #2b2b2b; color: #ff6b4a; font-family: Arial; padding: 20px;">
                <h2>❌ Error generating graph</h2>
                <p>{str(e)}</p>
            </body>
            </html>
            """
# ================== Nodes + Graph Panel ==================
class NodesGraphWidget(QWidget):
    def __init__(self, ros_collector):
        super().__init__()
        self.ros_collector = ros_collector
        self.selected_topic = None
        self.is_closing = False  # Add closing flag
        self.setup_ui()

        # Initialize topic selector immediately
        self.populate_topic_selector()
        
        # Set up update timer that also refreshes the topic selector
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_display)
        self.update_timer.start(3000)

    def closeEvent(self, event):
        """Handle widget closing"""
        self.is_closing = True
        self.update_timer.stop()
        if hasattr(self, 'graph_widget'):
            self.graph_widget.close()
        event.accept()

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        # --- Controls ---
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(10)
        
        # Topic filter label and selector
        filter_label = QLabel("🔎 Topic Filter:")
        filter_label.setFixedWidth(100)  # Fixed width for alignment
        controls_layout.addWidget(filter_label)
        
        self.topic_selector = QComboBox()
        self.topic_selector.setMinimumWidth(250)
        self.topic_selector.setToolTip("Select a topic to filter nodes by publishers/subscribers")
        self.topic_selector.currentIndexChanged.connect(self.on_topic_selected)
        controls_layout.addWidget(self.topic_selector)

        # Refresh button
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.setFixedWidth(100)
        refresh_btn.clicked.connect(self.refresh_nodes)
        controls_layout.addWidget(refresh_btn)
        
        # Clear filter button
        clear_filter_btn = QPushButton("❌ Clear")
        clear_filter_btn.setFixedWidth(80)
        clear_filter_btn.setToolTip("Clear topic filter and show all nodes")
        clear_filter_btn.clicked.connect(self.clear_filter)
        controls_layout.addWidget(clear_filter_btn)
        
        controls_layout.addStretch()
        layout.addLayout(controls_layout)

        # Status label to show filter state - COMPACT version
        self.filter_status_label = QLabel("Showing all nodes")
        self.filter_status_label.setStyleSheet("color: #4a9eff; font-size: 11px; padding: 2px; margin: 0;")
        self.filter_status_label.setFixedHeight(20)  # Fixed height to prevent gap
        layout.addWidget(self.filter_status_label)

        splitter = QSplitter(Qt.Horizontal)

        # Left panel: Node Details
        node_group = QGroupBox("🗂️ Node Details")
        node_layout = QVBoxLayout(node_group)
        node_layout.setContentsMargins(5, 10, 5, 5)

        self.nodes_tree = QTreeWidget()
        self.nodes_tree.setHeaderLabels(["Node/Topic", "Type", "Count"])
        header = self.nodes_tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setStretchLastSection(True)

        # Enable selection & context menu
        self.nodes_tree.setSelectionMode(QTreeWidget.SingleSelection)
        self.nodes_tree.setSelectionBehavior(QTreeWidget.SelectItems)
        self.nodes_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.nodes_tree.customContextMenuRequested.connect(self.show_context_menu)

        node_layout.addWidget(self.nodes_tree)
        splitter.addWidget(node_group)

        # Right panel: Graph Visualization
        graph_group = QGroupBox("🌐 ROS 2 System Graph")
        graph_layout = QVBoxLayout(graph_group)
        graph_layout.setContentsMargins(5, 10, 5, 5)
        self.graph_widget = GraphVisualizationWidget(self.ros_collector)
        graph_layout.addWidget(self.graph_widget)
        splitter.addWidget(graph_group)

        # Set splitter proportions (40% nodes, 60% graph)
        splitter.setSizes([400, 600])
        
        layout.addWidget(splitter)
        self.setLayout(layout)

    def clear_filter(self):
        """Clear the topic filter and show all nodes"""
        if self.is_closing:
            return
        self.topic_selector.blockSignals(True)
        self.topic_selector.setCurrentIndex(0)  # "All Topics"
        self.topic_selector.blockSignals(False)
        self.selected_topic = None
        self.filter_status_label.setText("Showing all nodes")
        self.filter_status_label.setStyleSheet("color: #4a9eff; font-size: 11px;")
        self.update_nodes_display()

    def show_context_menu(self, pos: QPoint):
        if self.is_closing:
            return
        item = self.nodes_tree.itemAt(pos)
        if not item:
            return

        menu = QMenu(self)
        copy_action = menu.addAction("📋 Copy Name")
        action = menu.exec_(self.nodes_tree.viewport().mapToGlobal(pos))
        if action == copy_action:
            text = item.text(0)  # first column text
            QApplication.clipboard().setText(text)
            # Show a brief tooltip instead of message box for less intrusion
            QToolTip.showText(QCursor.pos(), f"Copied: {text}", self, QRect(), 2000)

    def on_topic_selected(self, idx):
        if self.is_closing:
            return
        if idx == 0:  # "All Topics"
            self.selected_topic = None
            self.filter_status_label.setText("Showing all nodes")
            self.filter_status_label.setStyleSheet("color: #4a9eff; font-size: 11px;")
        else:
            self.selected_topic = self.topic_selector.currentText()
            self.filter_status_label.setText(f"Filtered by: {self.selected_topic}")
            self.filter_status_label.setStyleSheet("color: #ff6b4a; font-size: 11px;")
        
        self.update_nodes_display()

    def populate_topic_selector(self):
        """Populate the topic selector with available topics"""
        if self.is_closing:
            return
            
        self.topic_selector.blockSignals(True)
        
        current_selection = self.topic_selector.currentText()
        self.topic_selector.clear()
        self.topic_selector.addItem("All Topics")
        
        # Collect all unique topics from nodes
        topics = set()
        for info in self.ros_collector.nodes_info.values():
            topics.update(info.get("publishers", []))
            topics.update(info.get("subscribers", []))
        
        # Also include topics from topics_info for completeness
        for topic_name in self.ros_collector.topics_info.keys():
            if 'parameter_events' not in topic_name and '/rosout' not in topic_name:
                topics.add(topic_name)
        
        # Add sorted topics to selector
        for topic in sorted(topics):
            if 'parameter_events' not in topic and '/rosout' not in topic:
                self.topic_selector.addItem(topic)
        
        # Restore previous selection if it still exists
        if current_selection and current_selection != "All Topics":
            index = self.topic_selector.findText(current_selection)
            if index >= 0:
                self.topic_selector.setCurrentIndex(index)
            else:
                self.topic_selector.setCurrentIndex(0)
        else:
            self.topic_selector.setCurrentIndex(0)
        
        self.topic_selector.blockSignals(False)

    def refresh_nodes(self):
        """Manual refresh triggered by button"""
        if self.is_closing:
            return
        self.ros_collector.update_nodes_info()
        self.populate_topic_selector()
        self.update_nodes_display()

    def update_display(self):
        """Update both the topic selector and nodes display"""
        if self.is_closing:
            return
        self.populate_topic_selector()
        self.update_nodes_display()

    def update_nodes_display(self):
        """Update the nodes tree display with current filter"""
        if self.is_closing:
            return
            
        self.nodes_tree.clear()
        
        nodes_count = 0
        filtered_count = 0
        
        for node_name, info in self.ros_collector.nodes_info.items():
            name = node_name.split('/')[-1]
            if 'parameter_events' in name or '/rosout' in node_name:
                continue
                
            nodes_count += 1
            
            # Apply topic filter if selected
            if self.selected_topic:
                has_topic = (self.selected_topic in info.get('publishers', []) or 
                           self.selected_topic in info.get('subscribers', []))
                if not has_topic:
                    continue
                filtered_count += 1
            
            # Create node item
            node_item = QTreeWidgetItem([f"📦 {name}", "Node", ""])
            node_item.setFlags(node_item.flags() | Qt.ItemIsSelectable | Qt.ItemIsEnabled)

            # Publishers
            publishers = [p for p in info.get('publishers', []) 
                         if 'parameter_events' not in p and '/rosout' not in p]
            if publishers:
                pub_item = QTreeWidgetItem(["📤 Publishers", "", str(len(publishers))])
                for p in publishers:
                    child = QTreeWidgetItem([p, "Publisher", ""])
                    child.setFlags(child.flags() | Qt.ItemIsSelectable | Qt.ItemIsEnabled)
                    pub_item.addChild(child)
                node_item.addChild(pub_item)

            # Subscribers
            subscribers = [s for s in info.get('subscribers', []) 
                          if 'parameter_events' not in s and '/rosout' not in s]
            if subscribers:
                sub_item = QTreeWidgetItem(["📥 Subscribers", "", str(len(subscribers))])
                for s in subscribers:
                    child = QTreeWidgetItem([s, "Subscriber", ""])
                    child.setFlags(child.flags() | Qt.ItemIsSelectable | Qt.ItemIsEnabled)
                    sub_item.addChild(child)
                node_item.addChild(sub_item)

            self.nodes_tree.addTopLevelItem(node_item)
        
        # Update status label with count information - COMPACT version
        if self.selected_topic:
            self.filter_status_label.setText(f"Filtered: {self.selected_topic} | {filtered_count}/{nodes_count} nodes")
        else:
            self.filter_status_label.setText(f"Showing all {nodes_count} nodes")
        
        self.nodes_tree.expandAll()
        
        # Auto-resize columns to fit content
        for i in range(self.nodes_tree.columnCount()):
            self.nodes_tree.resizeColumnToContents(i)



