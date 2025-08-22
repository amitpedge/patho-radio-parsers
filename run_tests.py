#!/usr/bin/env python3

import subprocess
import sys
import os

def run_all_tests():
    """Run all test suites for the medical report parser"""
    
    print("=" * 60)
    print("MEDICAL REPORT PARSER - COMPREHENSIVE TEST SUITE")
    print("=" * 60)
    
    test_files = [
        ('Basic Parser Test', 'test_parser.py'),
        ('Debug Missing Tests', 'debug_parser.py'),
        ('Document Classifier Test', 'document_classifier.py'),
        ('Radiology Parser Test', 'radiology_parser.py'),
        ('Comprehensive Test Suite', 'test_comprehensive_fixed.py')
    ]
    
    results = []
    
    for test_name, test_file in test_files:
        print(f"\n🧪 Running {test_name}...")
        print("-" * 40)
        
        try:
            result = subprocess.run([sys.executable, test_file], 
                                  capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                print(f"✅ {test_name} PASSED")
                results.append((test_name, True, result.stdout))
            else:
                print(f"❌ {test_name} FAILED")
                print(f"Error: {result.stderr}")
                results.append((test_name, False, result.stderr))
                
        except subprocess.TimeoutExpired:
            print(f"⏰ {test_name} TIMEOUT")
            results.append((test_name, False, "Test timed out"))
        except Exception as e:
            print(f"💥 {test_name} ERROR: {str(e)}")
            results.append((test_name, False, str(e)))
    
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, success, _ in results if success)
    total = len(results)
    
    for test_name, success, output in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print(f"\nOverall: {passed}/{total} tests passed ({passed/total:.1%})")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED!")
        return True
    else:
        print("⚠️  Some tests failed. Check individual outputs above.")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
