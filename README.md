# Cyrene Ranger Tracker

A PyQt5 desktop application for tracking Cyrene Imperium Ranger kills with automatic log detection, 24-hour cooldown timers, and web synchronization.

## Features

- **6 Ranger Tracking**: Desert, Biome, Zel, Robot, Atlas, and Swamp Rangers
- **Automatic Detection**: Monitors game chat log for mission completion messages
- **24-Hour Cooldown**: Real-time countdown timers for each ranger
- **Waypoint Integration**: One-click waypoint copying for each ranger location
- **Web Synchronization**: Syncs kill data with web API and displays global statistics
- **Anti-Cheat Protection**: Manual kill buttons disabled - relies solely on chat log detection
- **Dark Theme**: Modern, minimal dark-themed interface
- **Borderless Window**: Clean, minimal interface without window borders
- **Drag & Drop**: Click and drag to reposition the window

## Screenshots

The application features a compact 5-column layout:
- **WP Button**: Copy waypoint to clipboard
- **Ranger Button**: Display only (disabled for anti-cheat)
- **Global Kill Time**: Last global kill from web API
- **Player Kill Time**: Your last kill time
- **Countdown Timer**: Real-time 24-hour cooldown

## Installation

### Prerequisites

- Python 3.7+
- Windows 10/11 (tested on Windows)

### Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/cyrene-ranger-tracker.git
   cd cyrene-ranger-tracker
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**:
   ```bash
   python ranger_tracker.py
   ```

### Building Executable

To create a standalone executable:

```bash
python build.py
```

The executable will be created in the `dist/` folder.

## Configuration

### Game Log Path

The application automatically monitors the Entropia Universe chat log at:
```
C:\Users\<username>\Documents\Entropia Universe\chat.log
```

### Web API

The application is pre-configured to sync with the web API at:
```
https://gxj20apa60.execute-api.eu-west-1.amazonaws.com/dev/rangers
```

## Usage

### Automatic Kill Detection

The application automatically detects ranger kills by monitoring the game chat log. No manual intervention is required or possible - this prevents cheating and ensures accurate tracking.

### Automatic Detection

The application monitors the game chat log for these mission completion messages:
- `Mission completed (Turrelion Desert Imperium Ranger Hunt! (repeatable))`
- `Mission completed (Island Biome Imperium Ranger Hunt! (repeatable))`
- `Mission completed (Isle de Zel Imperium Ranger Hunt! (repeatable))`
- `Mission completed (Robot Base Z.R.Q. Imperium Ranger Hunt! (repeatable))`
- `Mission completed (Atlas Haven Imperium Ranger Hunt! (repeatable))`
- `Mission completed (Manuthale Swamp Imperium Ranger Hunt! (repeatable))`

When detected, kills are automatically recorded.

### Waypoints

Click the "WP" button next to any ranger to copy their waypoint to your clipboard.

### Status Indicators

- **Log: Connected** - Chat log monitoring is active
- **Web: Connected** - Web API synchronization is working

## Data Storage

- **Local Data**: Stored in `ranger_kills.json`
- **Web Sync**: Kill times are synced to DynamoDB via Lambda API
- **Global Stats**: Displays last global kill times from all users

## Web Application

The project includes a companion web application that displays global ranger kill statistics:

- **URL**: https://rangers.lootnanny.com
- **Features**: Real-time global kill times, responsive design
- **Backend**: AWS Lambda + DynamoDB + API Gateway
- **Frontend**: Static HTML/CSS/JavaScript hosted on S3

## Development

### Project Structure

```
CyreneOpt/
├── ranger_tracker.py          # Main desktop application
├── build.py                   # Build script for executable
├── test_app.py               # Core functionality tests
├── requirements.txt          # Python dependencies
├── CyreneRangerTracker.spec  # PyInstaller configuration
├── ranger_kills.json         # Local kill data (gitignored)
├── web-app/                  # Web application files
│   ├── index.html            # Web dashboard
│   ├── deploy_lambda.py      # Lambda/API Gateway deployment
│   ├── deploy_website.py     # S3/CloudFront deployment
│   ├── cleanup.py            # AWS resource cleanup
│   └── requirements.txt      # Web app dependencies
└── README.md                 # This file
```

### Testing

Run the test suite:

```bash
python test_app.py
```

### Deployment

#### Web Application

1. **Deploy Lambda and API Gateway**:
   ```bash
   cd web-app
   python deploy_lambda.py
   ```

2. **Deploy Website**:
   ```bash
   python deploy_website.py
   ```

3. **Cleanup** (when needed):
   ```bash
   python cleanup.py
   ```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built with PyQt5 for the desktop interface
- AWS services for web backend and hosting
- Entropia Universe community for inspiration

## Support

For issues and questions:
- Create an issue on GitHub
- Check the [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) for detailed architecture
- Review the [web-app/DEPLOYMENT_GUIDE.md](web-app/DEPLOYMENT_GUIDE.md) for deployment help
