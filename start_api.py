#!/usr/bin/env python3

import subprocess
import sys
import os
import time

def install_dependencies():
    """Install required dependencies"""
    print("📦 Installing dependencies...")
    
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def start_fastapi_server():
    """Start the FastAPI server"""
    print("🚀 Starting FastAPI server...")
    
    try:
        import uvicorn
        print("Server starting at: http://localhost:8000")
        print("API Documentation: http://localhost:8000/docs")
        uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
    except ImportError:
        print("❌ uvicorn not installed. Installing...")
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'uvicorn[standard]'])
        import uvicorn
        uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        return False

if __name__ == "__main__":
    if not install_dependencies():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("MEDICAL REPORT PARSER API SERVER")
    print("=" * 60)
    print("Server will be available at: http://localhost:8000")
    print("API Documentation: http://localhost:8000/docs")
    print("Press Ctrl+C to stop the server")
    print("=" * 60)
    
    start_fastapi_server()
