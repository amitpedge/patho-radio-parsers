#!/usr/bin/env python3

import re
from typing import Tuple, Dict
import logging

logger = logging.getLogger(__name__)

class DocumentClassifier:
    """Classifier to distinguish between pathology and radiology reports"""
    
    def __init__(self):
        self.pathology_keywords = [
            'CBC', 'HAEMATOLOGY', 'LEUCOCYTE', 'PLATELET', 'HAEMOGLOBIN',
            'RBC', 'WBC', 'NEUTROPHILS', 'LYMPHOCYTES', 'MONOCYTES',
            'EOSINOPHILS', 'BASOPHILS', 'ESR', 'PCV', 'MCV', 'MCH', 'MCHC',
            'COMPLETE BLOOD COUNT', 'DIFFERENTIAL COUNT', 'BLOOD TEST'
        ]
        
        self.radiology_keywords = [
            'IMPRESSION', 'FINDINGS', 'CT', 'MRI', 'X-RAY', 'ULTRASOUND',
            'RADIOGRAPH', 'SCAN', 'IMAGING', 'CONTRAST', 'AXIAL', 'SAGITTAL',
            'CORONAL', 'ENHANCEMENT', 'OPACITY', 'DENSITY', 'ATTENUATION',
            'VISUALIZATION', 'DEMONSTRATED', 'VISUALIZED', 'APPEARANCE'
        ]
        
        self.pathology_patterns = [
            r'Test\s+Name.*Result.*Unit.*Ref.*Interval',
            r'COMPLETE\s+BLOOD\s+COUNT',
            r'HAEMATOLOGY',
            r'\d+\.\d+\s+g/dL',
            r'\d+\s+/cu\.mm',
            r'Biological\s+Ref\.Interval'
        ]
        
        self.radiology_patterns = [
            r'IMPRESSION:',
            r'FINDINGS:',
            r'TECHNIQUE:',
            r'COMPARISON:',
            r'RECOMMENDATION:',
            r'No\s+acute\s+findings',
            r'within\s+normal\s+limits'
        ]
    
    def classify_document(self, text: str) -> Tuple[str, float]:
        """
        Classify document as pathology or radiology with confidence score
        
        Args:
            text: Document text to classify
            
        Returns:
            Tuple of (document_type, confidence_score)
        """
        text_upper = text.upper()
        
        pathology_score = sum(1 for keyword in self.pathology_keywords if keyword in text_upper)
        radiology_score = sum(1 for keyword in self.radiology_keywords if keyword in text_upper)
        
        pathology_pattern_score = sum(1 for pattern in self.pathology_patterns 
                                    if re.search(pattern, text, re.IGNORECASE))
        radiology_pattern_score = sum(1 for pattern in self.radiology_patterns 
                                    if re.search(pattern, text, re.IGNORECASE))
        
        total_pathology = pathology_score + (pathology_pattern_score * 2)
        total_radiology = radiology_score + (radiology_pattern_score * 2)
        
        total_score = total_pathology + total_radiology
        if total_score == 0:
            return "unknown", 0.0
        
        if total_pathology > total_radiology:
            confidence = total_pathology / total_score
            return "pathology", confidence
        elif total_radiology > total_pathology:
            confidence = total_radiology / total_score
            return "radiology", confidence
        else:
            return "unknown", 0.5
    
    def get_classification_details(self, text: str) -> Dict:
        """Get detailed classification information for debugging"""
        text_upper = text.upper()
        
        pathology_matches = [kw for kw in self.pathology_keywords if kw in text_upper]
        radiology_matches = [kw for kw in self.radiology_keywords if kw in text_upper]
        
        pathology_patterns_found = [pattern for pattern in self.pathology_patterns 
                                  if re.search(pattern, text, re.IGNORECASE)]
        radiology_patterns_found = [pattern for pattern in self.radiology_patterns 
                                  if re.search(pattern, text, re.IGNORECASE)]
        
        doc_type, confidence = self.classify_document(text)
        
        return {
            'document_type': doc_type,
            'confidence': confidence,
            'pathology_keywords_found': pathology_matches,
            'radiology_keywords_found': radiology_matches,
            'pathology_patterns_found': pathology_patterns_found,
            'radiology_patterns_found': radiology_patterns_found,
            'pathology_score': len(pathology_matches) + len(pathology_patterns_found) * 2,
            'radiology_score': len(radiology_matches) + len(radiology_patterns_found) * 2
        }

if __name__ == "__main__":
    classifier = DocumentClassifier()
    
    try:
        with open('/tmp/pathology_sample.txt', 'r') as f:
            sample_text = f.read()
        
        doc_type, confidence = classifier.classify_document(sample_text)
        details = classifier.get_classification_details(sample_text)
        
        print("=== DOCUMENT CLASSIFICATION TEST ===")
        print(f"Document Type: {doc_type}")
        print(f"Confidence: {confidence:.2f}")
        print(f"Pathology Score: {details['pathology_score']}")
        print(f"Radiology Score: {details['radiology_score']}")
        print(f"Pathology Keywords Found: {details['pathology_keywords_found'][:5]}")
        print(f"Radiology Keywords Found: {details['radiology_keywords_found'][:5]}")
        
    except FileNotFoundError:
        print("Sample pathology report not found. Run from medical_report_parser directory.")
