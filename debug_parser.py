#!/usr/bin/env python3

import sys
from pathology_parser import PathologyParser

def debug_missing_tests():
    """Debug why certain tests are not being extracted"""
    
    try:
        with open('/tmp/pathology_sample.txt', 'r') as f:
            sample_text = f.read()
    except FileNotFoundError:
        print("Error: Sample pathology report not found at /tmp/pathology_sample.txt")
        return
    
    lines = [line.strip() for line in sample_text.split('\n')]
    
    missing_tests = ['TOTAL LEUCOCYTE COUNT', 'PLATELET COUNT', 'ERYTHROCYTE SEDIMENTATION RATE']
    
    print("=== DEBUGGING MISSING TESTS ===")
    
    for test_name in missing_tests:
        print(f"\n🔍 Searching for: {test_name}")
        
        found_lines = []
        for i, line in enumerate(lines):
            line_upper = line.upper()
            if any(word in line_upper for word in test_name.split()):
                found_lines.append((i, line))
        
        if found_lines:
            print(f"Found {len(found_lines)} potential matches:")
            for line_num, line_content in found_lines:
                print(f"  Line {line_num}: '{line_content}'")
                
                if line_num < len(lines) - 5:
                    print("    Next 5 lines:")
                    for j in range(1, 6):
                        if line_num + j < len(lines):
                            print(f"      {line_num + j}: '{lines[line_num + j]}'")
        else:
            print("❌ No matches found")
    
    print("\n=== SEARCHING FOR NUMERIC VALUES ===")
    numeric_lines = []
    for i, line in enumerate(lines):
        if line.strip() and line.strip().replace('.', '').isdigit():
            numeric_lines.append((i, line))
    
    print(f"Found {len(numeric_lines)} numeric lines:")
    for line_num, line_content in numeric_lines[:20]:
        print(f"  Line {line_num}: '{line_content}'")

if __name__ == "__main__":
    debug_missing_tests()
