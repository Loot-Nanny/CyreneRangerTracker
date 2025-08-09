import sys
import json
import os
import time
import re
import requests
import pyperclip
from datetime import datetime, timedelta, timezone
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                             QWidget, QPushButton, QLabel, QGridLayout, QMessageBox)
from PyQt5.QtCore import QTimer, QThread, pyqtSignal, Qt
from PyQt5.QtGui import QFont, QPalette, QColor


def get_current_posix_timestamp_milliseconds() -> int:
    return datetime.now(timezone.utc).timestamp()


RANGER_WAYPOINTS = {
    "Atlas": "/wp [Planet Cyrene, 138583, 76341, 119, Atlas Imperium Ranger - Tier 1]",
    "Swamp": "/wp [Planet Cyrene, 132178, 75481, 133, Rana Imperium Ranger - Tier 1]",
    "Desert": "/wp [Planet Cyrene, 135886, 79766, 158, Desert Imperium Ranger - Tier 2]",
    "Robot": "/wp [Planet Cyrene, 131891, 77821, 110, ZRQ Robot Base Imperium Ranger - Tier 2]",
    "Biome": "/wp [Planet Cyrene, 137425, 80713, 112, Biome Imperium Ranger - Tier 3]",
    "Zel": "/wp [Planet Cyrene, 137955, 75290, 114, Zel Imperium Ranger - Tier 3]",
}


class LogMonitorThread(QThread):
    """Thread for monitoring the game log file"""
    ranger_killed_signal = pyqtSignal(str)  # Signal emitted when a ranger is detected as killed
    
    def __init__(self, log_file_path, ranger_messages):
        super().__init__()
        self.log_file_path = log_file_path
        self.ranger_messages = ranger_messages
        self.running = True
        self.last_position = 0
        
    def run(self):
        """Monitor the log file for ranger kill messages"""
        # Initialize last position to end of file on startup
        if os.path.exists(self.log_file_path):
            try:
                with open(self.log_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    f.seek(0, 2)  # Seek to end of file
                    self.last_position = f.tell()
                    print(f"📁 Log monitoring initialized at position: {self.last_position}")
            except Exception as e:
                print(f"Error initializing log monitoring: {e}")
                self.last_position = 0
        
        while self.running:
            try:
                if os.path.exists(self.log_file_path):
                    with open(self.log_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        # Seek to last known position
                        f.seek(self.last_position)
                        
                        # Read new lines
                        new_lines = f.readlines()
                        self.last_position = f.tell()
                        
                        # Only process new lines (not empty)
                        if new_lines:
                            print(f"📝 Processing {len(new_lines)} new log lines")
                            
                            # Check each new line for ranger kill messages using regex
                            for line in new_lines:
                                line = line.strip()
                                for ranger_name, message_pattern in self.ranger_messages.items():
                                    if re.search(message_pattern, line, re.IGNORECASE):
                                        print(f"🎯 Detected mission completion: {ranger_name}")
                                        self.ranger_killed_signal.emit(ranger_name)
                                        break
                                    
            except Exception as e:
                print(f"Log monitoring error: {e}")
                
            # Sleep for a short time before checking again
            time.sleep(0.5)
    
    def stop(self):
        """Stop the monitoring thread"""
        self.running = False

class RangerTracker(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Cyrene Ranger Tracker - 24h Cooldown")
        self.setGeometry(100, 100, 600, 400)  # Smaller window size
        self.setWindowFlags(Qt.FramelessWindowHint)  # Borderless only
        
        # Variables for window dragging
        self.dragging = False
        self.offset = None
        
        # Data file for storing kill times (player kills)
        self.data_file = "ranger_kills.json"
        
        # Global kill data from web API
        self.global_ranger_data = {}
        
        # Log file monitoring setup
        self.log_file_path = os.path.expanduser("~/Documents/Entropia Universe/chat.log")
        
        # Ranger message patterns using regex for mission completion messages
        self.ranger_messages = {
            "Desert Ranger": r'Mission completed \(Turrelion Desert Imperium Ranger Hunt! \(repeatable\)\)',
            "Biome Ranger": r'Mission completed \(Island Biome Imperium Ranger Hunt! \(repeatable\)\)', 
            "Zel Ranger": r'Mission completed \(Isle de Zel Imperium Ranger Hunt! \(repeatable\)\)',
            "Robot Ranger": r'Mission completed \(Robot Base Z\.R\.Q\. Imperium Ranger Hunt! \(repeatable\)\)',
            "Atlas Ranger": r'Mission completed \(Atlas Haven Imperium Ranger Hunt! \(repeatable\)\)',
            "Swamp Ranger": r'Mission completed \(Manuthale Swamp Imperium Ranger Hunt! \(repeatable\)\)'
        }
        
        # Log monitoring thread
        self.log_monitor = None
        
        # Web API configuration - hardcoded
        self.web_api_url = "https://gxj20apa60.execute-api.eu-west-1.amazonaws.com/dev/rangers"
        self.web_api_enabled = True
        
        # Load player data after web API is configured
        self.ranger_data = self.load_data()
        
        # Initialize UI
        self.init_ui()
        
        # Load global data after UI is initialized
        self.load_global_data()
        
        # Setup timer for countdown updates
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_countdowns)
        self.timer.start(1000)  # Update every second
        
        # Setup timer for global data updates
        self.global_timer = QTimer()
        self.global_timer.timeout.connect(self.load_global_data)
        self.global_timer.start(60000)  # Update every minute
        
        # Update countdowns immediately
        self.update_countdowns()
        
        # Start log monitoring
        self.start_log_monitoring()
        
        # Save synced data back to local file
        self.save_data()
        
        # Update status labels
        self.update_status_labels()
    
    def load_data(self):
        """Load ranger kill data from JSON file and sync with web API"""
        local_data = {}
        
        # Load local data first
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r') as f:
                    local_data = json.load(f)
            except:
                pass
        
        return local_data
    
    def load_global_data(self):
        """Load global ranger kill data from web API"""
        if self.web_api_enabled and self.web_api_url:
            try:
                response = requests.get(self.web_api_url, timeout=5)
                if response.status_code == 200:
                    api_data = response.json()
                    
                    # Convert API data format to global format
                    for ranger_name, ranger_info in api_data.items():
                        if 'last_killed' in ranger_info:
                            # Store Unix timestamp (milliseconds) for global data
                            self.global_ranger_data[ranger_name] = ranger_info['last_killed']
                    
                    # Update UI to reflect global data changes
                    self.update_global_labels()
                    
                else:
                    print(f"❌ Failed to load global data: {response.status_code}")
            except Exception as e:
                print(f"❌ Global data load error: {e}")
    
    def update_global_labels(self):
        """Update global kill time labels"""
        for ranger_name in self.ranger_buttons.keys():
            if ranger_name in self.global_ranger_data:
                global_timestamp = int(self.global_ranger_data[ranger_name])
                global_time_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(global_timestamp))
                self.global_kill_labels[ranger_name].setText(f"Global: {global_time_str}")
            else:
                self.global_kill_labels[ranger_name].setText("Global: Never")
    
    def save_data(self):
        """Save ranger kill data to JSON file"""
        with open(self.data_file, 'w') as f:
            json.dump(self.ranger_data, f, indent=2)
    
    def init_ui(self):
        """Initialize the user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(2)  # Very compact spacing
        main_layout.setContentsMargins(10, 10, 10, 5)  # Minimal margins, less bottom padding
        
        # Grid layout for ranger buttons and info (5 columns)
        grid_layout = QGridLayout()
        grid_layout.setSpacing(3)  # Very compact grid spacing
        
        # Ranger names
        rangers = [
            "Desert Ranger", "Biome Ranger", "Zel Ranger",
            "Robot Ranger", "Atlas Ranger", "Swamp Ranger"
        ]
        
        # Create buttons and labels
        self.wp_buttons = {}
        self.ranger_buttons = {}
        self.global_kill_labels = {}
        self.player_kill_labels = {}
        self.countdown_labels = {}
        
        for i, ranger in enumerate(rangers):
            row = i  # Start from row 0 (no headers)
            
            # Create waypoint button
            wp_button = QPushButton("WP")
            wp_button.setMinimumHeight(35)
            wp_button.setMaximumWidth(40)
            wp_button.setFont(QFont("Arial", 7, QFont.Weight.Bold))
            wp_button.clicked.connect(lambda checked, r=ranger: self.copy_waypoint(r))
            wp_button.setStyleSheet("background-color: #2a4a6a; border: 2px solid #3a8b6a; color: #ffffff;")
            self.wp_buttons[ranger] = wp_button
            grid_layout.addWidget(wp_button, row, 0)
            
            # Create ranger button (disabled - auto-detection only)
            button = QPushButton(ranger)
            button.setMinimumHeight(35)  # Smaller button height
            button.setFont(QFont("Arial", 8, QFont.Weight.Bold))  # Smaller font
            button.setEnabled(False)  # Disabled - no manual kills
            button.setToolTip("Manual kills disabled - relies on chat log detection")
            self.ranger_buttons[ranger] = button
            grid_layout.addWidget(button, row, 1)
            
            # Create global kill time label
            global_kill_label = QLabel("Global: Never")
            global_kill_label.setFont(QFont("Arial", 7))  # Smaller font
            global_kill_label.setAlignment(Qt.AlignCenter)
            global_kill_label.setWordWrap(True)
            self.global_kill_labels[ranger] = global_kill_label
            grid_layout.addWidget(global_kill_label, row, 2)
            
            # Create player kill time label
            player_kill_label = QLabel("Player: Never")
            player_kill_label.setFont(QFont("Arial", 7))  # Smaller font
            player_kill_label.setAlignment(Qt.AlignCenter)
            player_kill_label.setWordWrap(True)
            self.player_kill_labels[ranger] = player_kill_label
            grid_layout.addWidget(player_kill_label, row, 3)
            
            # Create countdown label
            countdown_label = QLabel("Ready")
            countdown_label.setFont(QFont("Arial", 8, QFont.Weight.Bold))  # Smaller font
            countdown_label.setAlignment(Qt.AlignCenter)
            self.countdown_labels[ranger] = countdown_label
            grid_layout.addWidget(countdown_label, row, 4)
        
        main_layout.addLayout(grid_layout)
        
        # Add status and close buttons at the bottom
        bottom_layout = QHBoxLayout()
        
        # Log monitoring status
        self.log_status_label = QLabel("Log: Disconnected")
        self.log_status_label.setFont(QFont("Arial", 7))
        self.log_status_label.setStyleSheet("color: #ff6b6b;")
        bottom_layout.addWidget(self.log_status_label)
        
        # Web API status
        self.web_status_label = QLabel("Web: Disconnected")
        self.web_status_label.setFont(QFont("Arial", 7))
        self.web_status_label.setStyleSheet("color: #ff6b6b;")
        bottom_layout.addWidget(self.web_status_label)
        
        # Close button
        close_button = QPushButton("Close")
        close_button.setMinimumHeight(25)  # Smaller close button
        close_button.setFont(QFont("Arial", 8, QFont.Weight.Bold))  # Smaller font
        close_button.clicked.connect(self.close)
        close_button.setStyleSheet("background-color: #4a2a2a; border: 2px solid #8b3a3a; color: #ffffff;")
        bottom_layout.addWidget(close_button)
        
        main_layout.addLayout(bottom_layout)
        
        # Enable mouse tracking for dragging
        self.setMouseTracking(True)
        central_widget.setMouseTracking(True)
        
        # Apply dark theme
        self.apply_dark_theme()
        
        # Update status labels
        self.update_status_labels()
    
    def ranger_killed(self, ranger_name, auto_detected=False):
        """Handle ranger kill button press or auto-detection"""
        current_time = get_current_posix_timestamp_milliseconds()
        print(f"Logging Timestamp: {current_time}")

        # Record the kill
        self.ranger_data[ranger_name] = current_time
        self.save_data()
        
        # Update the countdown immediately
        self.update_countdowns()
               
        # Update web API if enabled
        if self.web_api_enabled and self.web_api_url:
            self.update_web_api(ranger_name, current_time)
        
    def copy_waypoint(self, ranger_name):
        """Copy waypoint to clipboard"""
        # Map ranger names to waypoint keys
        waypoint_map = {
            "Desert Ranger": "Desert",
            "Biome Ranger": "Biome", 
            "Zel Ranger": "Zel",
            "Robot Ranger": "Robot",
            "Atlas Ranger": "Atlas",
            "Swamp Ranger": "Swamp"
        }
        
        waypoint_key = waypoint_map.get(ranger_name)
        if waypoint_key and waypoint_key in RANGER_WAYPOINTS:
            waypoint_text = RANGER_WAYPOINTS[waypoint_key]
            pyperclip.copy(waypoint_text)
    
    def update_status_labels(self):
        """Update connection status labels"""
        # Update log status
        if os.path.exists(self.log_file_path):
            self.log_status_label.setText("Log: Connected")
            self.log_status_label.setStyleSheet("color: #6bcf7f;")
        else:
            self.log_status_label.setText("Log: File not found")
            self.log_status_label.setStyleSheet("color: #ff6b6b;")
        
        # Update web API status
        if self.web_api_enabled and self.web_api_url:
            self.web_status_label.setText("Web: Connected")
            self.web_status_label.setStyleSheet("color: #6bcf7f;")
        else:
            self.web_status_label.setText("Web: Disconnected")
            self.web_status_label.setStyleSheet("color: #ff6b6b;")
    
    def update_countdowns(self):
        """Update all countdown timers"""
        current_time = get_current_posix_timestamp_milliseconds()

        for ranger_name, button in self.ranger_buttons.items():
            countdown_label = self.countdown_labels[ranger_name]
            player_kill_label = self.player_kill_labels[ranger_name]
            
            if ranger_name in self.ranger_data:
                last_kill_time = self.ranger_data[ranger_name]
                if not last_kill_time:
                    continue 

                seconds_since_kill = current_time - last_kill_time
                
                local_kill_time_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(last_kill_time))
                player_kill_label.setText(f"Last Kill: {local_kill_time_str}")
                
                if seconds_since_kill < 86400:
                    # Still on cooldown
                    remaining_time = int(last_kill_time + 86400 - current_time)
                    hours, remainder = divmod(remaining_time, 3600)
                    minutes, seconds = divmod(remainder, 60)
                    
                    countdown_text = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
                    countdown_label.setText(countdown_text)
                    countdown_label.setStyleSheet("color: #ff6b6b; font-weight: bold;")
                    button.setStyleSheet("background-color: #4a2a2a; border: 2px solid #8b3a3a; color: #cccccc;")
                else:
                    # Ready to kill
                    countdown_label.setText("Ready")
                    countdown_label.setStyleSheet("color: #6bcf7f; font-weight: bold;")
                    button.setStyleSheet("background-color: #2a4a2a; border: 2px solid #3a8b3a; color: #ffffff;")
            else:
                # Never killed
                player_kill_label.setText("Player: Never")
                countdown_label.setText("Ready")
                countdown_label.setStyleSheet("color: #6bcf7f; font-weight: bold;")
                button.setStyleSheet("background-color: #2a4a2a; border: 2px solid #3a8b3a; color: #ffffff;")
    
    def mousePressEvent(self, event):
        """Handle mouse press for window dragging"""
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.offset = event.pos()
    
    def mouseMoveEvent(self, event):
        """Handle mouse move for window dragging"""
        if self.dragging and self.offset:
            new_pos = event.globalPos() - self.offset
            self.move(new_pos)
    
    def mouseReleaseEvent(self, event):
        """Handle mouse release for window dragging"""
        if event.button() == Qt.LeftButton:
            self.dragging = False
            self.offset = None
    
    def apply_dark_theme(self):
        """Apply dark theme styling to the application"""
        # Dark theme stylesheet
        dark_style = """
        QMainWindow {
            background-color: #2b2b2b;
            color: #ffffff;
        }
        QWidget {
            background-color: #2b2b2b;
            color: #ffffff;
        }
        QPushButton {
            background-color: #404040;
            border: 2px solid #555555;
            color: #ffffff;
            border-radius: 5px;
            padding: 5px;
        }
        QPushButton:hover {
            background-color: #505050;
            border-color: #666666;
        }
        QPushButton:pressed {
            background-color: #303030;
        }
        QPushButton:disabled {
            background-color: #3a2a2a;
            border-color: #5a3a3a;
            color: #888888;
        }
        QLabel {
            background-color: transparent;
            color: #ffffff;
        }
        QGridLayout {
            background-color: transparent;
        }
        QVBoxLayout {
            background-color: transparent;
        }
        """
        self.setStyleSheet(dark_style)
    
    def start_log_monitoring(self):
        """Start monitoring the game log file"""
        try:
            self.log_monitor = LogMonitorThread(self.log_file_path, self.ranger_messages)
            self.log_monitor.ranger_killed_signal.connect(self.auto_ranger_killed)
            self.log_monitor.start()
            print(f"Log monitoring started for: {self.log_file_path}")
            
            # Update status labels
            self.update_status_labels()
                
        except Exception as e:
            print(f"Failed to start log monitoring: {e}")
            self.update_status_labels()
    
    def stop_log_monitoring(self):
        """Stop monitoring the game log file"""
        if self.log_monitor:
            self.log_monitor.stop()
            self.log_monitor.wait()
            print("Log monitoring stopped")
            self.update_status_labels()
    
    def auto_ranger_killed(self, ranger_name):
        """Automatically record a ranger kill from log detection"""
        print(f"Auto-detected kill: {ranger_name}")
        self.ranger_killed(ranger_name, auto_detected=True)
    
    def update_ranger_messages(self, new_messages):
        """Update the ranger message patterns"""
        self.ranger_messages.update(new_messages)
        if self.log_monitor:
            self.log_monitor.ranger_messages = self.ranger_messages
    

    
    def update_web_api(self, ranger_name, kill_time):
        """Update ranger kill time via web API"""
        try:
            unix_timestamp = int(kill_time)
            payload = {
                "ranger_name": ranger_name,
                "last_killed": unix_timestamp
            }
            
            response = requests.post(self.web_api_url, json=payload, timeout=5)
            
            if response.status_code == 200:
                print(f"✅ Web API updated: {ranger_name}")
            else:
                print(f"❌ Web API error: {response.status_code} - {response.text}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Web API request failed: {e}")
        except Exception as e:
            print(f"❌ Web API error: {e}")
    
    def closeEvent(self, event):
        """Handle application close event"""
        self.stop_log_monitoring()
        event.accept()
    
    def keyPressEvent(self, event):
        """Handle keyboard shortcuts"""
        if event.key() == Qt.Key_Escape:
            self.close()

def main():
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Set dark palette
    palette = app.palette()
    palette.setColor(palette.Window, QColor(43, 43, 43))
    palette.setColor(palette.WindowText, QColor(255, 255, 255))
    palette.setColor(palette.Base, QColor(64, 64, 64))
    palette.setColor(palette.AlternateBase, QColor(53, 53, 53))
    palette.setColor(palette.ToolTipBase, QColor(255, 255, 255))
    palette.setColor(palette.ToolTipText, QColor(255, 255, 255))
    palette.setColor(palette.Text, QColor(255, 255, 255))
    palette.setColor(palette.Button, QColor(64, 64, 64))
    palette.setColor(palette.ButtonText, QColor(255, 255, 255))
    palette.setColor(palette.BrightText, QColor(255, 0, 0))
    palette.setColor(palette.Link, QColor(42, 130, 218))
    palette.setColor(palette.Highlight, QColor(42, 130, 218))
    palette.setColor(palette.HighlightedText, QColor(255, 255, 255))
    app.setPalette(palette)
    
    # Create and show the main window
    window = RangerTracker()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
