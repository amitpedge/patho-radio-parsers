#!/usr/bin/env python3

import sys
import time
from pathology_parser import PathologyParser
import json

def test_with_sample_report():
    """Test the parser with the provided sample pathology report"""
    
    try:
        with open('/tmp/pathology_sample.txt', 'r') as f:
            sample_text = f.read()
    except FileNotFoundError:
        print("Error: Sample pathology report not found at /tmp/pathology_sample.txt")
        return False
    
    print("=" * 60)
    print("TESTING PATHOLOGY PARSER WITH SAMPLE REPORT")
    print("=" * 60)
    
    parser = PathologyParser()
    
    start_time = time.time()
    parsed_report = parser.parse_report(sample_text)
    parsing_time = time.time() - start_time
    
    print(f"\n⏱️  PARSING TIME: {parsing_time:.3f} seconds")
    print(f"📊 CONFIDENCE SCORE: {parsed_report.confidence:.2f}")
    print(f"🧪 TESTS EXTRACTED: {len(parsed_report.tests)}")
    
    print("\n" + "=" * 40)
    print("PATIENT INFORMATION")
    print("=" * 40)
    patient = parsed_report.patient_info
    print(f"Name: {patient.name}")
    print(f"Age/Gender: {patient.age}/{patient.gender}")
    print(f"Patient ID: {patient.patient_id}")
    print(f"Barcode: {patient.barcode_no}")
    print(f"Referred By: {patient.referred_by}")
    print(f"Registration No: {patient.registration_no}")
    print(f"Analyzed: {patient.analyzed_date}")
    
    print("\n" + "=" * 40)
    print("TEST RESULTS")
    print("=" * 40)
    
    for i, test in enumerate(parsed_report.tests, 1):
        status_emoji = {
            "normal": "✅",
            "high": "🔴",
            "low": "🔵",
            "unknown": "❓"
        }.get(test.status.value, "❓")
        
        print(f"\n{i}. {test.test_name}")
        print(f"   Category: {test.category}")
        print(f"   Result: {test.result} {test.unit or ''}")
        print(f"   Reference: {test.reference_range or 'N/A'}")
        print(f"   Status: {status_emoji} {test.status.value.upper()}")
    
    if parsed_report.parsing_errors:
        print("\n" + "=" * 40)
        print("PARSING ERRORS")
        print("=" * 40)
        for error in parsed_report.parsing_errors:
            print(f"❌ {error}")
    
    json_output = parser.to_json(parsed_report)
    with open('/tmp/parsed_report.json', 'w') as f:
        f.write(json_output)
    
    print(f"\n💾 JSON output saved to: /tmp/parsed_report.json")
    
    print("\n" + "=" * 40)
    print("PERFORMANCE ASSESSMENT")
    print("=" * 40)
    
    file_size_kb = len(sample_text) / 1024
    print(f"📄 Input size: {file_size_kb:.1f} KB")
    print(f"⚡ Processing speed: {file_size_kb/parsing_time:.1f} KB/sec")
    
    if parsing_time < 1.0:
        print("🚀 EXCELLENT: Sub-second parsing time")
    elif parsing_time < 2.0:
        print("✅ GOOD: Fast parsing time")
    else:
        print("⚠️  SLOW: Consider optimization")
    
    expected_tests = [
        "TOTAL LEUCOCYTE COUNT", "HAEMOGLOBIN", "RED BLOOD CELLS", 
        "PACKED CELL VOLUME", "MEAN CORPUSCULAR VOLUME", "MEAN CORPUSCULAR HEMOGLOBIN",
        "MEAN CORPUSCULAR HEMOGLOBIN CONCENTRATION", "RED CELL DISTRIBUTION WIDTH",
        "NEUTROPHILS", "LYMPHOCYTES", "MONOCYTES", "EOSINOPHILS",
        "PLATELET COUNT", "MEAN PLATELET VOLUME", "PLATELET DISTRIBUTION WIDTH",
        "ERYTHROCYTE SEDIMENTATION RATE"
    ]
    
    extracted_test_names = [test.test_name for test in parsed_report.tests]
    matches = sum(1 for expected in expected_tests if any(expected in extracted for extracted in extracted_test_names))
    accuracy = matches / len(expected_tests) * 100
    
    print(f"🎯 ACCURACY: {accuracy:.1f}% ({matches}/{len(expected_tests)} expected tests found)")
    
    if accuracy >= 90:
        print("🏆 EXCELLENT: High accuracy parsing")
    elif accuracy >= 75:
        print("✅ GOOD: Acceptable accuracy")
    else:
        print("⚠️  NEEDS IMPROVEMENT: Low accuracy")
    
    print(f"\n📋 EXPECTED vs EXTRACTED TESTS:")
    print(f"Expected ({len(expected_tests)}): {expected_tests}")
    print(f"Extracted ({len(extracted_test_names)}): {extracted_test_names}")
    
    missing_tests = [test for test in expected_tests if not any(test in extracted for extracted in extracted_test_names)]
    if missing_tests:
        print(f"❌ Missing tests: {missing_tests}")
    
    extra_tests = [test for test in extracted_test_names if not any(expected in test for expected in expected_tests)]
    if extra_tests:
        print(f"➕ Extra tests found: {extra_tests}")
    
    tests_with_ranges = [test for test in parsed_report.tests if test.reference_range]
    range_extraction_rate = len(tests_with_ranges) / len(parsed_report.tests) if parsed_report.tests else 0
    print(f"\n📊 REFERENCE RANGES: {len(tests_with_ranges)}/{len(parsed_report.tests)} tests have ranges ({range_extraction_rate:.1%})")
    
    if range_extraction_rate >= 0.8:
        print("🏆 EXCELLENT: High reference range extraction")
    elif range_extraction_rate >= 0.5:
        print("✅ GOOD: Acceptable reference range extraction")
    else:
        print("⚠️  NEEDS IMPROVEMENT: Low reference range extraction")
    
    print(f"\n📋 EXPECTED vs EXTRACTED TESTS:")
    print(f"Expected ({len(expected_tests)}): {expected_tests}")
    print(f"Extracted ({len(extracted_test_names)}): {extracted_test_names}")
    
    missing_tests = [test for test in expected_tests if not any(test in extracted for extracted in extracted_test_names)]
    if missing_tests:
        print(f"❌ Missing tests: {missing_tests}")
    
    extra_tests = [test for test in extracted_test_names if not any(expected in test for expected in expected_tests)]
    if extra_tests:
        print(f"➕ Extra tests found: {extra_tests}")
    
    tests_with_ranges = [test for test in parsed_report.tests if test.reference_range]
    range_extraction_rate = len(tests_with_ranges) / len(parsed_report.tests) if parsed_report.tests else 0
    print(f"\n📊 REFERENCE RANGES: {len(tests_with_ranges)}/{len(parsed_report.tests)} tests have ranges ({range_extraction_rate:.1%})")
    
    if range_extraction_rate >= 0.8:
        print("🏆 EXCELLENT: High reference range extraction")
    elif range_extraction_rate >= 0.5:
        print("✅ GOOD: Acceptable reference range extraction")
    else:
        print("⚠️  NEEDS IMPROVEMENT: Low reference range extraction")
    
    return True

def run_performance_benchmark():
    """Run performance benchmarks with different text sizes"""
    print("\n" + "=" * 60)
    print("PERFORMANCE BENCHMARK")
    print("=" * 60)
    
    with open('/tmp/pathology_sample.txt', 'r') as f:
        base_text = f.read()
    
    parser = PathologyParser()
    
    sizes = [1, 2, 5, 10]  # Multipliers
    
    for multiplier in sizes:
        test_text = base_text * multiplier
        size_kb = len(test_text) / 1024
        
        start_time = time.time()
        parsed_report = parser.parse_report(test_text)
        parsing_time = time.time() - start_time
        
        print(f"📄 Size: {size_kb:.1f} KB | ⏱️  Time: {parsing_time:.3f}s | 🧪 Tests: {len(parsed_report.tests)} | ⚡ Speed: {size_kb/parsing_time:.1f} KB/s")

if __name__ == "__main__":
    success = test_with_sample_report()
    
    if success:
        run_performance_benchmark()
        print("\n🎉 All tests completed successfully!")
    else:
        print("\n❌ Tests failed!")
        sys.exit(1)
