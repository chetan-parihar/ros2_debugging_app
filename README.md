# ROS 2 Debug Desktop App 🚀

A comprehensive, GUI-based dashboard for monitoring, debugging, and managing ROS 2 (Robot Operating System) environments. This application provides a unified interface to visualize nodes, topics, transforms (TF), system performance, and perform utility tasks like bag recording and service calls.

**Developed by:** Chetan Parihar

## 🌟 Features

### 1. 📡 Topics Monitor
* Real-time list of active topics with types, publisher/subscriber counts, and Hz rates.
* **Echo Tool:** Double-click any topic to echo messages (supports both single-shot and continuous echo).
* Copy topic names and Frame IDs via context menu.

<img src="./App_images/Topic Monitor.png" width="80%" alt="Topic Monitor Dashboard Screenshot">
<br>
<img src="./App_images/Topic Monitor_1.png" width="80%" alt="Topic Echo Dashboard Screenshot">

* dubble click on topic name to echo topic once
* dubble click on frame id to get frame if

--- 

### 2. 🌐 Nodes & Graph
* Visual representation of the ROS 2 network topology.
* **Node Details:** Tree view showing specific publishers, subscribers, and services per node.
<img src="./App_images/Node_Graph_1.png" width="80%" alt="Node Graph Echo Dashboard Screenshot">

* Topic filtering to isolate specific connections.

---

### 3. 🌳 TF Tree Visualizer
* Generates and displays the Transform (TF) tree PDF within the app.
* **TF Publisher:** Built-in tool to broadcast static transforms (x, y, z, r, p, y) directly from the GUI.
* Auto-refresh capability to keep track of dynamic frames.
<img src="./App_images/Tree.png" width="80%" alt="Tree Dashboard Screenshot">

---

### 4. 📊 Performance & Power
* **System Monitor:** Real-time tracking of CPU, RAM, Disk I/O, and Network usage.
* **ROS Resource Analysis:** Breakdown of memory and CPU usage per ROS node/process.
* **Power Estimation:** Estimates power consumption based on computational load.
* **Logs:** Searchable system and ROS log viewer.

<img src="./App_images/Performance_power.png" width="80%" alt="Performance_power Dashboard Screenshot">
 
---
### 5. 🔧 Utilities
* **Bag Recorder:** Record specific topics or all data to `.mcap` or `.db3` files.
* **Bag Player:** Play back recorded data with rate control.

<img src="./App_images/Ros_bag.png" width="80%" alt="Performance_power Dashboard Screenshot">

<img src="./App_images/util_serice.png" width="80%" alt="Performance_power Dashboard Screenshot">

* **Service Caller:** GUI interface to call ROS 2 services with arguments (JSON/YAML format).


---

## 🛠️ Prerequisites

1.  **ROS 2 Distribution**: Tested on Humble Hawksbill (should work on Iron/Jazzy).
2.  **Python 3.8+**
3.  **System Packages**:
    You need the standard ROS tools and the TF2 tools for tree generation:
    ```bash
    sudo apt install ros-humble-desktop ros-humble-tf2-tools ros-humble-rmw-cyclonedds-cpp
    ```
    *(Replace `humble` with your specific ROS 2 distro)*

## 📦 Installation

1.  **Clone the repository:**
    ```bash
    git clone git@github.com:chetan-parihar/ros2_debugging_app.git
    cd ros2-debug-app
    ```

2.  **Install Python Dependencies:**
    It is recommended to use `pip` to install the GUI and system monitoring libraries:
    ```bash
    pip install -r requirements.txt
    ```

    *Note: If you encounter errors with PyQt5 on some Linux distributions, you may need to install the system package instead: `sudo apt install python3-pyqt5 python3-pyqt5.qtwebengine`.*

## 🚀 Usage

1.  **Source your ROS 2 environment:**
    Open a terminal and source your installation (and your workspace if applicable).
    ```bash
    source /opt/ros/humble/setup.bash
    # source ~/ros2_ws/install/setup.bash  (Optional: if debugging local nodes)
    ```

2.  **Run the Application:**
    Navigate to the directory containing `main.py` and run:
    ```bash
    python3 main.py
    ```

## 🐛 Troubleshooting

* **"ModuleNotFoundError: No module named 'rclpy'"**:
    Ensure you have sourced your ROS 2 environment (`source /opt/ros/humble/setup.bash`) before running the script.

* **TF Tree not showing**:
    Ensure `tf2_tools` is installed (`sudo apt install ros-humble-tf2-tools`). The app relies on `view_frames` to generate the PDF.

* **Graph View is empty**:
    The graph view requires `PyQtWebEngine`. If you installed via pip and it fails, try installing the system package: `sudo apt install python3-pyqt5.qtwebengine`.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

[License Type, e.g., MIT]
