"""
Setup configuration for cisco-jasper-notifications package.
"""

from setuptools import setup, find_packages
import os

# Read long description from README
with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# Read version from package
version = {}
with open("jasper_notifications/__init__.py", "r") as fp:
    for line in fp:
        if line.startswith("__version__"):
            exec(line, version)

setup(
    name="cisco-jasper-notifications",
    version=version.get("__version__", "0.1.0"),
    author="Your Name",
    author_email="your.email@example.com",
    description="Python library for Cisco Jasper IoT Control Center push notifications",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-username/cisco-jasper-notifications",
    project_urls={
        "Bug Tracker": "https://github.com/your-username/cisco-jasper-notifications/issues",
        "Documentation": "https://cisco-jasper-notifications.readthedocs.io",
        "Source Code": "https://github.com/your-username/cisco-jasper-notifications",
    },
    packages=find_packages(exclude=["tests", "examples"]),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Internet :: WWW/HTTP :: HTTP Servers",
        "Topic :: System :: Networking",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.7",
    install_requires=[
        # Core dependencies - minimal for library use
    ],
    extras_require={
        "flask": [
            "flask>=2.0.0",
        ],
        "fastapi": [
            "fastapi>=0.95.0",
            "uvicorn[standard]>=0.20.0",
        ],
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "pytest-asyncio>=0.20.0",
            "black>=22.0.0",
            "flake8>=5.0.0",
            "mypy>=0.990",
            "isort>=5.10.0",
        ],
        "docs": [
            "sphinx>=5.0.0",
            "sphinx-rtd-theme>=1.0.0",
        ],
        "all": [
            "flask>=2.0.0",
            "fastapi>=0.95.0",
            "uvicorn[standard]>=0.20.0",
        ],
    },
    keywords=[
        "cisco",
        "jasper",
        "iot",
        "webhook",
        "push-notifications",
        "control-center",
        "automation",
        "m2m",
        "cellular",
    ],
    entry_points={
        "console_scripts": [
            # Add CLI tools if needed
        ],
    },
)
