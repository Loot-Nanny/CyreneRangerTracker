# Cyrene Ranger Tracker - Project Structure

## Overview
A PyQt5 desktop application for tracking Cyrene ranger kills with 24-hour cooldown timers, featuring web API integration and AWS deployment.

## Core Files

### Desktop Application
- `ranger_tracker.py` - Main PyQt5 application
- `requirements.txt` - Python dependencies
- `build.py` - Build script for creating executable
- `CyreneRangerTracker.spec` - PyInstaller configuration
- `run_ranger_tracker.bat` - Windows launcher script

### Data Files
- `ranger_kills.json` - Local kill time storage (auto-generated)
- `web_config.json` - Web API configuration

### Testing
- `test_app.py` - Core functionality tests

### Documentation
- `README.md` - Main project documentation

## Web Application (`web-app/`)

### Deployment Scripts
- `deploy_lambda.py` - Deploy Lambda function and API Gateway
- `deploy_website.py` - Deploy S3 website and CloudFront
- `upload_website.py` - Upload website content to S3
- `cleanup.py` - Clean up AWS resources
- `status.py` - Check deployment status

### Infrastructure
- `cloudformation_website.yml` - CloudFormation template for website
- `index.html` - Static website content

### Utilities
- `debug_stack.py` - Debug CloudFormation stacks
- `empty_bucket.py` - Empty S3 bucket
- `get_dns_info.py` - Get DNS information
- `test_website.py` - Test website accessibility

### Documentation
- `README.md` - Web app documentation
- `DEPLOYMENT_GUIDE.md` - Deployment guide

## Build Output
- `dist/` - PyInstaller output directory
- `build/` - PyInstaller build directory

## Key Features
- **Desktop App**: 6 ranger buttons with 24h cooldown timers
- **Web Dashboard**: Real-time ranger status display
- **AWS Integration**: Lambda API + DynamoDB + S3 website
- **Timezone Support**: UTC storage with local time display
- **Log Monitoring**: Automatic kill detection from game logs
- **Waypoint Copy**: Copy ranger locations to clipboard

## Architecture
- **Frontend**: PyQt5 desktop app + HTML/CSS/JS website
- **Backend**: AWS Lambda + DynamoDB
- **Infrastructure**: CloudFormation + API Gateway + CloudFront
- **Data Flow**: Desktop app ↔ Lambda API ↔ DynamoDB ↔ Website
