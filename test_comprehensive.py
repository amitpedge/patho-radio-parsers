#!/usr/bin/env python3

import pytest
import time
import json
import os
from pathology_parser import PathologyParser
from radiology_parser import RadiologyParser
from document_classifier import DocumentClassifier
from pdf_processor import PDFProcessor

class TestPathologyParser:
    """Comprehensive tests for pathology parser"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.parser = PathologyParser()
        
        try:
            with open('/tmp/pathology_sample.txt', 'r') as f:
                self.sample_text = f.read()
        except FileNotFoundError:
            pytest.skip("Sample pathology report not found")
    
    def test_sample_report_accuracy(self):
        """Test parser achieves >90% accuracy on sample report"""
        result = self.parser.parse_report(self.sample_text)
        
        expected_tests = [
            'TOTAL LEUCOCYTE COUNT', 'HAEMOGLOBIN', 'RED BLOOD CELLS',
            'PACKED CELL VOLUME', 'MEAN CORPUSCULAR VOLUME', 
            'MEAN CORPUSCULAR HEMOGLOBIN', 'MEAN CORPUSCULAR HEMOGLOBIN CONCENTRATION',
            'RED CELL DISTRIBUTION WIDTH', 'NEUTROPHILS', 'LYMPHOCYTES', 
            'MONOCYTES', 'EOSINOPHILS', 'PLATELET COUNT', 
            'MEAN PLATELET VOLUME', 'PLATELET DISTRIBUTION WIDTH',
            'ERYTHROCYTE SEDIMENTATION RATE'
        ]
        
        extracted_names = [test.test_name for test in result.tests]
        matches = sum(1 for expected in expected_tests 
                     if any(expected in extracted for extracted in extracted_names))
        accuracy = matches / len(expected_tests)
        
        print(f"Accuracy: {accuracy:.1%} ({matches}/{len(expected_tests)})")
        print(f"Expected: {expected_tests}")
        print(f"Extracted: {extracted_names}")
        
        assert accuracy >= 0.9, f"Accuracy {accuracy:.1%} below 90% threshold"
    
    def test_reference_ranges_extracted(self):
        """Test that reference ranges are properly extracted"""
        result = self.parser.parse_report(self.sample_text)
        
        tests_with_ranges = [test for test in result.tests if test.reference_range]
        range_extraction_rate = len(tests_with_ranges) / len(result.tests) if result.tests else 0
        
        print(f"Tests with reference ranges: {len(tests_with_ranges)}/{len(result.tests)}")
        for test in tests_with_ranges[:5]:  # Show first 5
            print(f"  {test.test_name}: {test.reference_range}")
        
        assert range_extraction_rate >= 0.8, f"Only {range_extraction_rate:.1%} of tests have reference ranges"
    
    def test_patient_info_extraction(self):
        """Test patient information extraction"""
        result = self.parser.parse_report(self.sample_text)
        patient = result.patient_info
        
        assert patient.name is not None, "Patient name not extracted"
        assert patient.age is not None, "Patient age not extracted"
        assert patient.patient_id is not None, "Patient ID not extracted"
        
        print(f"Patient: {patient.name}, Age: {patient.age}, ID: {patient.patient_id}")
    
    def test_performance_benchmark(self):
        """Test parsing performance meets requirements"""
        sizes = [1, 2, 5, 10]  # Multipliers
        
        for multiplier in sizes:
            test_text = self.sample_text * multiplier
            size_kb = len(test_text) / 1024
            
            start_time = time.time()
            result = self.parser.parse_report(test_text)
            parsing_time = time.time() - start_time
            
            speed_kb_per_sec = size_kb / parsing_time if parsing_time > 0 else 0
            
            print(f"Size: {size_kb:.1f} KB, Time: {parsing_time:.3f}s, Speed: {speed_kb_per_sec:.1f} KB/s")
            
            if size_kb >= 10:  # 10KB+ (scaled down for testing)
                assert parsing_time < 5.0, f"Performance too slow: {parsing_time:.3f}s for {size_kb:.1f} KB"

class TestRadiologyParser:
    """Tests for radiology parser"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.parser = RadiologyParser()
        
        self.sample_radiology = """
        PATIENT: Jane Smith
        AGE: 55
        STUDY DATE: 08/22/2025
        
        CLINICAL HISTORY: Shortness of breath, rule out pulmonary embolism
        
        TECHNIQUE: CT angiography of the chest was performed with IV contrast.
        
        FINDINGS: The main pulmonary artery and its branches are patent without evidence of pulmonary embolism. The lungs show no focal consolidation. Small bilateral pleural effusions are noted. The heart size is normal.
        
        IMPRESSION: 
        1. No evidence of pulmonary embolism.
        2. Small bilateral pleural effusions.
        
        RECOMMENDATION: Clinical correlation recommended. Follow-up chest imaging in 6 weeks if symptoms persist.
        """
    
    def test_section_extraction(self):
        """Test extraction of radiology report sections"""
        result = self.parser.parse_report(self.sample_radiology)
        
        assert 'findings' in result.sections, "Findings section not extracted"
        assert 'impression' in result.sections, "Impression section not extracted"
        assert 'technique' in result.sections, "Technique section not extracted"
        
        print(f"Sections found: {list(result.sections.keys())}")
        print(f"Findings: {result.findings[:100]}...")
        print(f"Impression: {result.impression[:100]}...")
    
    def test_entity_extraction(self):
        """Test medical entity extraction"""
        result = self.parser.parse_report(self.sample_radiology)
        
        anatomy_entities = [e for e in result.entities if e.label == "ANATOMY"]
        pathology_entities = [e for e in result.entities if e.label == "PATHOLOGY"]
        
        assert len(anatomy_entities) > 0, "No anatomical entities extracted"
        assert len(pathology_entities) > 0, "No pathological entities extracted"
        
        print(f"Anatomy entities: {[e.text for e in anatomy_entities]}")
        print(f"Pathology entities: {[e.text for e in pathology_entities]}")

class TestDocumentClassifier:
    """Tests for document classifier"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.classifier = DocumentClassifier()
        
        try:
            with open('/tmp/pathology_sample.txt', 'r') as f:
                self.pathology_text = f.read()
        except FileNotFoundError:
            self.pathology_text = "CBC HAEMATOLOGY LEUCOCYTE PLATELET test results"
        
        self.radiology_text = """
        FINDINGS: CT scan of the chest shows normal lung parenchyma.
        IMPRESSION: No acute findings. Normal chest CT.
        RECOMMENDATION: Clinical correlation recommended.
        """
    
    def test_pathology_classification(self):
        """Test pathology report classification"""
        doc_type, confidence = self.classifier.classify_document(self.pathology_text)
        
        assert doc_type == "pathology", f"Expected pathology, got {doc_type}"
        assert confidence > 0.7, f"Low confidence: {confidence}"
        
        print(f"Pathology classification: {doc_type} (confidence: {confidence:.2f})")
    
    def test_radiology_classification(self):
        """Test radiology report classification"""
        doc_type, confidence = self.classifier.classify_document(self.radiology_text)
        
        assert doc_type == "radiology", f"Expected radiology, got {doc_type}"
        assert confidence > 0.7, f"Low confidence: {confidence}"
        
        print(f"Radiology classification: {doc_type} (confidence: {confidence:.2f})")

class TestPDFProcessor:
    """Tests for PDF processor"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.processor = PDFProcessor()
    
    def test_text_validation(self):
        """Test text validation logic"""
        valid_text = "Patient John Doe, age 45, test results show normal findings"
        invalid_text = "abc123"
        
        assert self.processor.validate_extraction(valid_text), "Valid text failed validation"
        assert not self.processor.validate_extraction(invalid_text), "Invalid text passed validation"
    
    def test_pdf_extraction_if_available(self):
        """Test PDF extraction if sample file is available"""
        sample_pdf = "/home/ubuntu/attachments/d24bb133-db7d-43cf-ae33-9d83c926f88e/Star+Labs+Pathology.pdf"
        
        if os.path.exists(sample_pdf):
            text = self.processor.extract_text(sample_pdf)
            assert len(text) > 100, "Extracted text too short"
            assert self.processor.validate_extraction(text), "Extracted text failed validation"
            print(f"PDF extraction successful: {len(text)} characters")
        else:
            pytest.skip("Sample PDF not available")

def run_comprehensive_tests():
    """Run all tests and generate report"""
    print("=" * 60)
    print("COMPREHENSIVE MEDICAL REPORT PARSER TESTS")
    print("=" * 60)
    
    test_results = {}
    
    try:
        print("\n--- PATHOLOGY PARSER TESTS ---")
        pathology_tests = TestPathologyParser()
        pathology_tests.setup_method()
        
        try:
            pathology_tests.test_sample_report_accuracy()
            test_results['pathology_accuracy'] = 'PASS'
        except Exception as e:
            test_results['pathology_accuracy'] = f'FAIL: {e}'
        
        try:
            pathology_tests.test_reference_ranges_extracted()
            test_results['reference_ranges'] = 'PASS'
        except Exception as e:
            test_results['reference_ranges'] = f'FAIL: {e}'
        
        try:
            pathology_tests.test_patient_info_extraction()
            test_results['patient_info'] = 'PASS'
        except Exception as e:
            test_results['patient_info'] = f'FAIL: {e}'
        
        try:
            pathology_tests.test_performance_benchmark()
            test_results['performance'] = 'PASS'
        except Exception as e:
            test_results['performance'] = f'FAIL: {e}'
        
        print("\n--- DOCUMENT CLASSIFIER TESTS ---")
        classifier_tests = TestDocumentClassifier()
        classifier_tests.setup_method()
        
        try:
            classifier_tests.test_pathology_classification()
            classifier_tests.test_radiology_classification()
            test_results['classification'] = 'PASS'
        except Exception as e:
            test_results['classification'] = f'FAIL: {e}'
        
        print("\n--- RADIOLOGY PARSER TESTS ---")
        radiology_tests = TestRadiologyParser()
        radiology_tests.setup_method()
        
        try:
            radiology_tests.test_section_extraction()
            radiology_tests.test_entity_extraction()
            test_results['radiology_parsing'] = 'PASS'
        except Exception as e:
            test_results['radiology_parsing'] = f'FAIL: {e}'
        
        print("\n--- PDF PROCESSOR TESTS ---")
        pdf_tests = TestPDFProcessor()
        pdf_tests.setup_method()
        
        try:
            pdf_tests.test_text_validation()
            pdf_tests.test_pdf_extraction_if_available()
            test_results['pdf_processing'] = 'PASS'
        except Exception as e:
            test_results['pdf_processing'] = f'FAIL: {e}'
        
    except Exception as e:
        print(f"Test setup error: {e}")
    
    print("\n" + "=" * 60)
    print("TEST RESULTS SUMMARY")
    print("=" * 60)
    
    for test_name, result in test_results.items():
        status = "✅ PASS" if result == 'PASS' else "❌ FAIL"
        print(f"{test_name:25s}: {status}")
        if result != 'PASS':
            print(f"                         {result}")
    
    passed = sum(1 for result in test_results.values() if result == 'PASS')
    total = len(test_results)
    
    print(f"\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    
    return test_results

if __name__ == "__main__":
    run_comprehensive_tests()
