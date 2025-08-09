#!/usr/bin/env python3
"""
Setup script for Cyrene Ranger Tracker
"""

from setuptools import setup, find_packages
import os

# Read the README file
def read_readme():
    with open("README.md", "r", encoding="utf-8") as fh:
        return fh.read()

# Read requirements
def read_requirements():
    with open("requirements.txt", "r", encoding="utf-8") as fh:
        return [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="cyrene-ranger-tracker",
    version="1.0.0",
    author="Cyrene Ranger Tracker Team",
    author_email="your-email@example.com",
    description="A PyQt5 desktop application for tracking Cyrene Imperium Ranger kills",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/cyrene-ranger-tracker",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Games/Entertainment",
        "Topic :: Desktop Environment",
    ],
    python_requires=">=3.7",
    install_requires=read_requirements(),
    entry_points={
        "console_scripts": [
            "cyrene-ranger-tracker=ranger_tracker:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
    keywords="entropia universe cyrene ranger tracker pyqt desktop",
    project_urls={
        "Bug Reports": "https://github.com/yourusername/cyrene-ranger-tracker/issues",
        "Source": "https://github.com/yourusername/cyrene-ranger-tracker",
        "Documentation": "https://github.com/yourusername/cyrene-ranger-tracker#readme",
    },
)
