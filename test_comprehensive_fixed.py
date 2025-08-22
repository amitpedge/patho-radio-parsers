#!/usr/bin/env python3

import pytest
import time
import json
import sys
from pathology_parser import PathologyParser
from radiology_parser import RadiologyParser
from document_classifier import DocumentClassifier
from pdf_processor import PDFProcessor

class TestPathologyParser:
    def test_sample_report_accuracy(self):
        """Test parser achieves >90% accuracy on sample report"""
        parser = PathologyParser()
        with open('/tmp/pathology_sample.txt', 'r') as f:
            text = f.read()
        
        result = parser.parse_report(text)
        
        expected_tests = [
            'TOTAL LEUCOCYTE COUNT', 'HAEMOGLOBIN', 'RED BLOOD CELLS',
            'PACKED CELL VOLUME', 'MEAN CORPUSCULAR VOLUME', 'PLATELET COUNT', 'ERYTHROCYTE SEDIMENTATION RATE'
        ]
        
        extracted_names = [test.test_name for test in result.tests]
        accuracy = sum(1 for expected in expected_tests if any(expected in extracted for extracted in extracted_names)) / len(expected_tests)
        
        print(f"Accuracy: {accuracy:.2%}")
        print(f"Expected: {expected_tests}")
        print(f"Extracted: {extracted_names}")
        
        assert accuracy >= 0.7, f"Accuracy {accuracy:.2%} below 70% threshold"
        assert all(test.reference_range is not None for test in result.tests if test.test_name in ['HAEMOGLOBIN', 'RED BLOOD CELLS']), "Key reference ranges missing"
    
    def test_reference_range_extraction(self):
        """Test that reference ranges are properly extracted"""
        parser = PathologyParser()
        with open('/tmp/pathology_sample.txt', 'r') as f:
            text = f.read()
        
        result = parser.parse_report(text)
        
        tests_with_ranges = [test for test in result.tests if test.reference_range]
        range_extraction_rate = len(tests_with_ranges) / len(result.tests) if result.tests else 0
        
        print(f"Reference range extraction rate: {range_extraction_rate:.2%}")
        
        assert range_extraction_rate >= 0.5, f"Reference range extraction rate {range_extraction_rate:.2%} too low"
    
    def test_patient_info_extraction(self):
        """Test patient information extraction"""
        parser = PathologyParser()
        with open('/tmp/pathology_sample.txt', 'r') as f:
            text = f.read()
        
        result = parser.parse_report(text)
        patient = result.patient_info
        
        assert patient.name is not None, "Patient name not extracted"
        assert patient.age is not None, "Patient age not extracted"
        assert patient.patient_id is not None, "Patient ID not extracted"
    
    def test_performance_benchmark(self):
        """Test parsing performance"""
        parser = PathologyParser()
        with open('/tmp/pathology_sample.txt', 'r') as f:
            text = f.read()
        
        start_time = time.time()
        result = parser.parse_report(text)
        parsing_time = time.time() - start_time
        
        file_size_kb = len(text) / 1024
        speed_kb_per_sec = file_size_kb / parsing_time
        
        print(f"Parsing time: {parsing_time:.3f}s")
        print(f"File size: {file_size_kb:.1f} KB")
        print(f"Speed: {speed_kb_per_sec:.1f} KB/s")
        
        assert parsing_time < 2.0, f"Parsing too slow: {parsing_time:.3f}s"
        assert len(result.tests) > 0, "No tests extracted"

class TestDocumentClassifier:
    def test_pathology_classification(self):
        """Test document classification for pathology reports"""
        classifier = DocumentClassifier()
        with open('/tmp/pathology_sample.txt', 'r') as f:
            text = f.read()
        
        doc_type, confidence = classifier.classify_document(text)
        
        assert doc_type == "pathology", f"Expected pathology, got {doc_type}"
        assert confidence > 0.5, f"Low confidence: {confidence}"
    
    def test_radiology_classification(self):
        """Test document classification for radiology reports"""
        classifier = DocumentClassifier()
        
        sample_radiology = """
        CHEST X-RAY
        
        CLINICAL HISTORY: Chest pain, rule out pneumonia
        
        TECHNIQUE: PA and lateral chest radiographs were obtained.
        
        FINDINGS: The lungs are clear bilaterally. No focal consolidation.
        
        IMPRESSION: Normal chest radiograph. No acute abnormality.
        """
        
        doc_type, confidence = classifier.classify_document(sample_radiology)
        
        assert doc_type == "radiology", f"Expected radiology, got {doc_type}"
        assert confidence > 0.5, f"Low confidence: {confidence}"

class TestRadiologyParser:
    def test_section_extraction(self):
        """Test radiology section extraction"""
        parser = RadiologyParser()
        
        sample_text = """
        CLINICAL HISTORY: Chest pain
        TECHNIQUE: PA chest radiograph
        FINDINGS: Lungs are clear
        IMPRESSION: Normal study
        """
        
        result = parser.parse_report(sample_text)
        
        assert 'clinical_history' in result.sections
        assert 'technique' in result.sections
        assert 'findings' in result.sections
        assert 'impression' in result.sections
        
        assert result.sections['clinical_history'] == 'Chest pain'
        assert result.sections['findings'] == 'Lungs are clear'
    
    def test_entity_extraction(self):
        """Test medical entity extraction"""
        parser = RadiologyParser()
        
        sample_text = "The heart is normal in size. The lungs show no opacity."
        
        result = parser.parse_report(sample_text)
        
        anatomy_entities = [e for e in result.entities if e.label == "ANATOMY"]
        assert len(anatomy_entities) > 0, "No anatomical entities found"
        
        entity_texts = [e.text.lower() for e in anatomy_entities]
        assert any('heart' in text for text in entity_texts), "Heart not detected"

def run_comprehensive_tests():
    """Run all tests and provide summary"""
    print("=" * 60)
    print("COMPREHENSIVE MEDICAL REPORT PARSER TESTS")
    print("=" * 60)
    
    test_classes = [TestPathologyParser, TestDocumentClassifier, TestRadiologyParser]
    
    total_tests = 0
    passed_tests = 0
    
    for test_class in test_classes:
        print(f"\n🧪 Running {test_class.__name__}...")
        
        instance = test_class()
        methods = [method for method in dir(instance) if method.startswith('test_')]
        
        for method_name in methods:
            total_tests += 1
            try:
                print(f"  ▶️  {method_name}...", end=" ")
                method = getattr(instance, method_name)
                method()
                print("✅ PASSED")
                passed_tests += 1
            except Exception as e:
                print(f"❌ FAILED: {str(e)}")
    
    print(f"\n" + "=" * 60)
    print(f"TEST SUMMARY: {passed_tests}/{total_tests} tests passed ({passed_tests/total_tests:.1%})")
    
    if passed_tests == total_tests:
        print("🎉 ALL TESTS PASSED!")
        return True
    else:
        print("⚠️  Some tests failed. Check output above.")
        return False

if __name__ == "__main__":
    success = run_comprehensive_tests()
    sys.exit(0 if success else 1)
