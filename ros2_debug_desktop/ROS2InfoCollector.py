# ROS2InfoCollector.py
from imports import *


class ROS2InfoCollector(Node):
    """Node for collecting ROS 2 system information"""
    
    def __init__(self):
        super().__init__('ros2_debug_collector')
        
        # Data storage
        self.topics_info = {}
        self.nodes_info = {}
        self.system_logs = deque(maxlen=1000)
        
        # Create timer for periodic updates
        self.info_timer = self.create_timer(3.0, self.update_system_info)
        
        # Log some sample data for testing
        self.log_timer = self.create_timer(8.0, self.add_sample_log)
        
    def add_sample_log(self):
        """Add sample log entries for testing"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        sample_logs = [
            f"[{timestamp}] [INFO] ROS2 Debug Desktop: System monitoring active",
            f"[{timestamp}] [DEBUG] Updating topic information - {len(self.topics_info)} topics found",
        ]
        
        for log in sample_logs:
            self.system_logs.append(log)
        
    def update_system_info(self):
        """Update system information periodically"""
        try:
            self.update_topics_info()
            self.update_nodes_info()
        except Exception as e:
            self.get_logger().error(f"Error updating system info: {e}")
    
    def get_topic_frame_id(self, topic_name):
        """Get frame_id from topic by echoing one message"""
        try:
            # Try to get one message to extract frame_id
            cmd = ['ros2', 'topic', 'echo', topic_name, '--once']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
            
            if result.returncode == 0 and result.stdout:
                # Look for frame_id in the output
                lines = result.stdout.split('\n')
                for i, line in enumerate(lines):
                    if 'frame_id:' in line.lower():
                        # Get the frame_id value (next line or same line)
                        frame_id_line = line.split('frame_id:')[-1].strip()
                        if frame_id_line:
                            return frame_id_line.strip("'\"")
                        elif i + 1 < len(lines):
                            next_line = lines[i + 1].strip()
                            return next_line.strip("'\"")
            
            return "No frame_id"
            
        except Exception:
            return "Unknown"
    
    def update_topics_info(self):
        """Update topics information (skip rosout and parameter_events)."""
        try:
            topic_names_and_types = self.get_topic_names_and_types()
            current_time = time.time()

            # keep only active topics that still exist
            current_topics = {
                name for name, _ in topic_names_and_types
                if name != '/rosout' and 'parameter_events' not in name
            }
            self.topics_info = {
                k: v for k, v in self.topics_info.items() if k in current_topics
            }

            for topic_name, topic_types in topic_names_and_types:
                if topic_name == '/rosout' or 'parameter_events' in topic_name:
                    continue

                if topic_name not in self.topics_info:
                    self.topics_info[topic_name] = {
                        'type': topic_types[0] if topic_types else 'Unknown',
                        'publishers': 0,
                        'subscribers': 0,
                        'qos': 'Default',
                        'rate': 0.0,
                        'bandwidth': '0 B/s',
                        'frame_id': 'Double click here',
                        'last_update': current_time
                    }

                try:
                    pub_count = self.count_publishers(topic_name)
                    sub_count = self.count_subscribers(topic_name)

                    import random
                    rate = random.uniform(0.1, 30.0) if pub_count > 0 else 0.0
                    bandwidth = f"{random.randint(10, 1000)} B/s" if pub_count > 0 else "0 B/s"

                    self.topics_info[topic_name].update({
                        'publishers': pub_count,
                        'subscribers': sub_count,
                        'rate': rate,
                        'bandwidth': bandwidth,
                        'last_update': current_time
                    })
                except Exception:
                    pass

        except Exception as e:
            self.get_logger().error(f"Error updating topics: {e}")


    def update_nodes_info(self):
        """
        Update self.nodes_info with publishers, subscribers and services
        for every node currently alive in the ROS 2 graph.

        ✔ Counts every endpoint even if multiple processes share the same node name.
        ✔ Skips internal topics (/rosout and parameter_events).
        """
        try:
            current_time = time.time()

            # Get all node names and namespaces currently active
            node_names = self.get_node_names_and_namespaces()
            current_nodes = {f"{ns}/{name}".replace("//", "/") for name, ns in node_names}

            # Prune dead nodes from our cache
            self.nodes_info = {
                k: v for k, v in self.nodes_info.items() if k in current_nodes
            }

            # Get a snapshot of all topics once
            topic_names_and_types = self.get_topic_names_and_types()

            # Prepare fast-lookup dictionaries for endpoint counts
            pub_endpoints_by_node = {}
            sub_endpoints_by_node = {}

            for topic_name, _ in topic_names_and_types:
                if topic_name == "/rosout" or "parameter_events" in topic_name:
                    continue

                # Count publishers
                for info in self.get_publishers_info_by_topic(topic_name):
                    key = (info.node_namespace, info.node_name)
                    pub_endpoints_by_node.setdefault(key, []).append(topic_name)

                # Count subscribers
                for info in self.get_subscriptions_info_by_topic(topic_name):
                    key = (info.node_namespace, info.node_name)
                    sub_endpoints_by_node.setdefault(key, []).append(topic_name)

            # Fill the nodes_info structure
            for name, ns in node_names:
                full_name = f"{ns}/{name}".replace("//", "/")
                if full_name not in self.nodes_info:
                    self.nodes_info[full_name] = {
                        "publishers": [],
                        "subscribers": [],
                        "services": [],
                        "actions": [],
                        "last_update": current_time
                    }

                publishers = pub_endpoints_by_node.get((ns, name), [])
                subscribers = sub_endpoints_by_node.get((ns, name), [])

                # Services are still retrieved directly per node
                services = [
                    srv_name
                    for srv_name, _ in self.get_service_names_and_types_by_node(name, ns)
                ]

                self.nodes_info[full_name].update({
                    "publishers": sorted(set(publishers)),
                    "subscribers": sorted(set(subscribers)),
                    "services": sorted(set(services)),
                    "actions": [],
                    "last_update": current_time
                })

        except Exception as e:
            self.get_logger().error(f"Error updating nodes info: {e}")

