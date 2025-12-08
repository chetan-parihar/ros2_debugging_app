# main.py
from ROS2DebugApp import *


def check_ros_environment():
    """Check if ROS 2 environment is properly set up"""
    try:
        # Check if ROS 2 commands are available
        subprocess.run(['ros2', '--help'], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def main():
    # Check ROS 2 environment first
    if not check_ros_environment():
        print("❌ ROS 2 environment not found!")
        print("Please make sure ROS 2 is installed and sourced:")
        print("  source /opt/ros/humble/setup.bash  # or your ROS 2 distro")
        print("  export ROS_DOMAIN_ID=0")
        sys.exit(1)
        
    # Set HighDPI attributes BEFORE creating QApplication
    if hasattr(Qt, 'AA_EnableHighDpiScaling'):
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, 'AA_UseHighDpiPixmaps'):
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
        
    # Set up application
    app = QApplication(sys.argv)
    app.setApplicationName("ROS 2 Debug Desktop")
    app.setApplicationVersion("2.0.0")
    app.setOrganizationName("ROS2 Tools - Developed by Chetan Parihar")
    
    # Set application style
    app.setStyle('Fusion')
    
    try:
        # Create and show main window
        main_window = ROS2DebugApp()
        
        # Set minimum size to prevent window from becoming too small
        main_window.setMinimumSize(1000, 700)
        
        # Allow window to be resized (this is the default, but explicit is good)
        main_window.setWindowFlags(Qt.Window)
        
        main_window.show()
        
        # Handle Ctrl+C gracefully
        import signal
        def signal_handler(sig, frame):
            print("\n🛑 Shutting down gracefully...")
            main_window.close()
            app.quit()
            
        signal.signal(signal.SIGINT, signal_handler)
        
        # Timer to allow Ctrl+C to work
        timer = QTimer()
        timer.timeout.connect(lambda: None)
        timer.start(500)
        
        print("🚀 ROS 2 Debug Desktop started successfully!")
        print("💡 Use Ctrl+C to exit gracefully")
        print("👨‍💻 Developed by: Chetan Parihar")
        
        sys.exit(app.exec_())
        
    except KeyboardInterrupt:
        print("\n👋 Application interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Application error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()