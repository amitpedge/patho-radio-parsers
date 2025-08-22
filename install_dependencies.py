#!/usr/bin/env python3

import subprocess
import sys

def install_dependencies():
    """Install required dependencies for the medical report parser"""
    
    dependencies = [
        'fastapi==0.104.1',
        'uvicorn[standard]==0.24.0',
        'python-multipart==0.0.6',
        'pydantic==2.5.0',
        'python-dotenv==1.0.0',
        'PyPDF2==3.0.1',
        'pdfplumber==0.10.3',
        'pytesseract==0.3.10'
    ]
    
    print("Installing dependencies for medical report parser...")
    
    for dep in dependencies:
        try:
            print(f"Installing {dep}...")
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', dep])
            print(f"✅ Successfully installed {dep}")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install {dep}: {e}")
            return False
    
    print("\n🎉 All dependencies installed successfully!")
    return True

if __name__ == "__main__":
    install_dependencies()
