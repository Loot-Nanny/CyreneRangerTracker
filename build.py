#!/usr/bin/env python3
"""Build script for Cyrene Ranger Tracker"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n{description}...")
    print(f"Running: {command}")
    
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print("✓ Success!")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Error: {e}")
        if e.stdout:
            print("STDOUT:", e.stdout)
        if e.stderr:
            print("STDERR:", e.stderr)
        return False

def main():
    print("=== Cyrene Ranger Tracker Build Script ===")
    
    # Check if we're in the right directory
    if not os.path.exists("ranger_tracker.py"):
        print("Error: ranger_tracker.py not found in current directory")
        sys.exit(1)
    
    # Install dependencies if needed
    if not run_command("pip install -r requirements.txt", "Installing dependencies"):
        print("Failed to install dependencies")
        sys.exit(1)
    
    # Clean previous builds (with error handling)
    if os.path.exists("build"):
        print("\nCleaning previous build...")
        try:
            shutil.rmtree("build")
        except PermissionError:
            print("Warning: Could not remove build directory (may be in use)")
    
    if os.path.exists("dist"):
        print("Cleaning previous dist...")
        try:
            shutil.rmtree("dist")
        except PermissionError:
            print("Warning: Could not remove dist directory (may be in use)")
    
    # Build the executable using the spec file
    build_command = [
        "python -m PyInstaller",
        "CyreneRangerTracker.spec"
    ]
    
    # Remove empty icon parameter if no icon exists
    build_command = [cmd for cmd in build_command if cmd]
    
    if not run_command(" ".join(build_command), "Building executable"):
        print("Failed to build executable")
        sys.exit(1)
    
    # Check if build was successful
    exe_path = Path("dist/CyreneRangerTracker.exe")
    if exe_path.exists():
        print(f"\n✓ Build successful!")
        print(f"Executable created: {exe_path.absolute()}")
        print(f"Size: {exe_path.stat().st_size / (1024*1024):.1f} MB")
        
        # Create a simple launcher script
        with open("run_ranger_tracker.bat", "w") as f:
            f.write("@echo off\n")
            f.write("echo Starting Cyrene Ranger Tracker...\n")
            f.write("start \"\" \"dist\\CyreneRangerTracker.exe\"\n")
        
        print("\n✓ Created run_ranger_tracker.bat for easy launching")
        
    else:
        print("✗ Build failed - executable not found")
        sys.exit(1)

if __name__ == "__main__":
    main()
