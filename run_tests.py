#!/usr/bin/env python3
"""
Startup script for the Memory & Concurrency Optimization Project
This script helps you run the different versions and tests easily
"""

import subprocess
import sys
import time
import os
from typing import List, Dict

def run_command(command: List[str], description: str):
    """Run a command and handle errors"""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {' '.join(command)}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(command, check=True, capture_output=False)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed with exit code {e.returncode}")
        return False
    except KeyboardInterrupt:
        print(f"\n⏹️  {description} interrupted by user")
        return False

def check_dependencies():
    """Check if required dependencies are installed"""
    print("Checking dependencies...")
    
    try:
        import fastapi
        import uvicorn
        import psutil
        import aiohttp
        print("✅ All dependencies are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please run: pip install -r requirements.txt")
        return False

def main():
    """Main function with menu options"""
    print("🚀 Memory & Concurrency Optimization Project")
    print("=" * 50)
    
    if not check_dependencies():
        return
    
    while True:
        print("\nChoose an option:")
        print("1. Run Original Version (with issues)")
        print("2. Run Optimized Version (fixed)")
        print("3. Test Original Version (5K requests)")
        print("4. Test Optimized Version (10K requests)")
        print("5. Race Condition Test (Original)")
        print("6. Race Condition Test (Optimized)")
        print("7. Install Dependencies")
        print("8. Exit")
        
        choice = input("\nEnter your choice (1-8): ").strip()
        
        if choice == "1":
            print("\nStarting original version server...")
            print("Open http://localhost:8000 in your browser")
            print("Press Ctrl+C to stop the server")
            run_command([sys.executable, "main.py"], "Original Version Server")
            
        elif choice == "2":
            print("\nStarting optimized version server...")
            print("Open http://localhost:8000 in your browser")
            print("Press Ctrl+C to stop the server")
            run_command([sys.executable, "main_optimized.py"], "Optimized Version Server")
            
        elif choice == "3":
            print("\nTesting original version with 5,000 requests...")
            print("This will demonstrate memory leaks and race conditions")
            run_command([sys.executable, "load_test.py"], "Original Load Test")
            
        elif choice == "4":
            print("\nTesting optimized version with 10,000 requests...")
            print("This will demonstrate the fixes and optimizations")
            run_command([sys.executable, "load_test_optimized.py"], "Optimized Load Test")
            
        elif choice == "5":
            print("\nRunning race condition test on original version...")
            print("This will detect race conditions quickly")
            run_command([sys.executable, "race_test.py"], "Original Race Test")
            
        elif choice == "6":
            print("\nRunning race condition test on optimized version...")
            print("This should run 10,000 iterations without race conditions")
            run_command([sys.executable, "race_test_optimized.py"], "Optimized Race Test")
            
        elif choice == "7":
            print("\nInstalling dependencies...")
            run_command([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], "Dependency Installation")
            
        elif choice == "8":
            print("\n👋 Goodbye!")
            break
            
        else:
            print("❌ Invalid choice. Please enter 1-8.")

if __name__ == "__main__":
    main()
