#!/usr/bin/env python3

import re
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)

@dataclass
class RadiologySection:
    section_type: str
    content: str
    confidence: float = 0.0

@dataclass
class RadiologyEntity:
    text: str
    label: str
    start_pos: int
    end_pos: int

@dataclass
class RadiologyReport:
    document_type: str = "radiology"
    confidence: float = 0.0
    patient_info: Optional[Dict] = None
    sections: Dict[str, str] = None
    entities: List[RadiologyEntity] = None
    findings: str = ""
    impression: str = ""
    recommendation: str = ""
    raw_text: str = ""
    parsing_errors: List[str] = None
    
    def __post_init__(self):
        if self.sections is None:
            self.sections = {}
        if self.entities is None:
            self.entities = []
        if self.parsing_errors is None:
            self.parsing_errors = []

class RadiologyParser:
    """Parser for unstructured radiology reports using NLP techniques"""
    
    def __init__(self):
        self.section_patterns = {
            'clinical_history': re.compile(
                r'(?:CLINICAL\s+HISTORY|HISTORY|INDICATION):?\s*(.*?)(?=TECHNIQUE|FINDINGS|IMPRESSION|$)', 
                re.IGNORECASE | re.DOTALL
            ),
            'technique': re.compile(
                r'TECHNIQUE:?\s*(.*?)(?=FINDINGS|IMPRESSION|COMPARISON|$)', 
                re.IGNORECASE | re.DOTALL
            ),
            'comparison': re.compile(
                r'COMPARISON:?\s*(.*?)(?=FINDINGS|IMPRESSION|TECHNIQUE|$)', 
                re.IGNORECASE | re.DOTALL
            ),
            'findings': re.compile(
                r'FINDINGS?:?\s*(.*?)(?=IMPRESSION|CONCLUSION|RECOMMENDATION|$)', 
                re.IGNORECASE | re.DOTALL
            ),
            'impression': re.compile(
                r'(?:IMPRESSION|CONCLUSION):?\s*(.*?)(?=RECOMMENDATION|FOLLOW.?UP|$)', 
                re.IGNORECASE | re.DOTALL
            ),
            'recommendation': re.compile(
                r'(?:RECOMMENDATION|FOLLOW.?UP):?\s*(.*?)$', 
                re.IGNORECASE | re.DOTALL
            )
        }
        
        self.anatomy_patterns = [
            r'\b(?:lung|heart|liver|kidney|brain|spine|chest|abdomen|pelvis|head|neck)\b',
            r'\b(?:aorta|vena cava|pulmonary|cardiac|hepatic|renal|cerebral)\b',
            r'\b(?:vertebra|disc|joint|bone|muscle|soft tissue)\b'
        ]
        
        self.pathology_patterns = [
            r'\b(?:mass|lesion|nodule|opacity|density|enhancement|fluid)\b',
            r'\b(?:fracture|dislocation|stenosis|occlusion|thrombosis)\b',
            r'\b(?:normal|abnormal|unremarkable|significant|suspicious)\b'
        ]
        
        self.measurement_patterns = [
            r'\d+\.?\d*\s*(?:mm|cm|m)\b',
            r'\d+\.?\d*\s*x\s*\d+\.?\d*\s*(?:mm|cm|m)\b'
        ]
    
    def parse_report(self, text: str) -> RadiologyReport:
        """
        Main parsing method for radiology reports
        
        Args:
            text: Raw radiology report text
            
        Returns:
            RadiologyReport object with extracted information
        """
        logger.info("Starting radiology report parsing...")
        
        report = RadiologyReport()
        report.raw_text = text
        
        try:
            report.patient_info = self._extract_patient_info(text)
            
            report.sections = self._extract_sections(text)
            
            report.findings = report.sections.get('findings', '')
            report.impression = report.sections.get('impression', '')
            report.recommendation = report.sections.get('recommendation', '')
            
            report.entities = self._extract_entities(text)
            
            report.confidence = self._calculate_confidence(report)
            
            logger.info(f"Radiology parsing completed. Found {len(report.sections)} sections, {len(report.entities)} entities")
            
        except Exception as e:
            error_msg = f"Error during radiology parsing: {str(e)}"
            logger.error(error_msg)
            report.parsing_errors.append(error_msg)
            report.confidence = 0.0
        
        return report
    
    def _extract_patient_info(self, text: str) -> Dict:
        """Extract basic patient information from radiology report"""
        patient_info = {}
        
        name_match = re.search(r'(?:Patient|Name):?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)', text, re.IGNORECASE)
        if name_match:
            patient_info['name'] = name_match.group(1)
        
        age_match = re.search(r'(?:Age|DOB):?\s*(\d+)', text, re.IGNORECASE)
        if age_match:
            patient_info['age'] = age_match.group(1)
        
        gender_match = re.search(r'(?:Gender|Sex):?\s*(Male|Female|M|F)', text, re.IGNORECASE)
        if gender_match:
            patient_info['gender'] = gender_match.group(1)
        
        date_match = re.search(r'(?:Date|Study Date):?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})', text, re.IGNORECASE)
        if date_match:
            patient_info['study_date'] = date_match.group(1)
        
        return patient_info
    
    def _extract_sections(self, text: str) -> Dict[str, str]:
        """Extract structured sections from radiology report"""
        sections = {}
        
        for section_name, pattern in self.section_patterns.items():
            match = pattern.search(text)
            if match:
                content = match.group(1).strip()
                content = re.sub(r'\s+', ' ', content)  # Normalize whitespace
                content = content.replace('\n', ' ').strip()
                sections[section_name] = content
                logger.info(f"Extracted {section_name}: {content[:50]}...")
        
        return sections
    
    def _extract_entities(self, text: str) -> List[RadiologyEntity]:
        """Extract medical entities from the text"""
        entities = []
        
        for pattern in self.anatomy_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                entity = RadiologyEntity(
                    text=match.group(0),
                    label="ANATOMY",
                    start_pos=match.start(),
                    end_pos=match.end()
                )
                entities.append(entity)
        
        for pattern in self.pathology_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                entity = RadiologyEntity(
                    text=match.group(0),
                    label="PATHOLOGY",
                    start_pos=match.start(),
                    end_pos=match.end()
                )
                entities.append(entity)
        
        for pattern in self.measurement_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                entity = RadiologyEntity(
                    text=match.group(0),
                    label="MEASUREMENT",
                    start_pos=match.start(),
                    end_pos=match.end()
                )
                entities.append(entity)
        
        unique_entities = []
        seen_positions = set()
        
        for entity in sorted(entities, key=lambda x: x.start_pos):
            pos_key = (entity.start_pos, entity.end_pos)
            if pos_key not in seen_positions:
                unique_entities.append(entity)
                seen_positions.add(pos_key)
        
        return unique_entities
    
    def _calculate_confidence(self, report: RadiologyReport) -> float:
        """Calculate confidence score based on extracted information"""
        confidence_factors = []
        
        if report.sections.get('findings'):
            confidence_factors.append(0.3)
        if report.sections.get('impression'):
            confidence_factors.append(0.3)
        if report.sections.get('technique'):
            confidence_factors.append(0.1)
        if report.sections.get('recommendation'):
            confidence_factors.append(0.1)
        
        if len(report.entities) > 0:
            confidence_factors.append(0.2)
        
        if report.patient_info:
            confidence_factors.append(0.1)
        
        return min(sum(confidence_factors), 1.0)
    
    def to_json(self, report: RadiologyReport) -> str:
        """Convert radiology report to JSON format"""
        return json.dumps(asdict(report), indent=2, default=str)

if __name__ == "__main__":
    sample_radiology_text = """
    PATIENT: John Doe
    AGE: 45
    STUDY DATE: 08/22/2025
    
    CLINICAL HISTORY: Chest pain, rule out pneumonia
    
    TECHNIQUE: PA and lateral chest radiographs were obtained.
    
    FINDINGS: The lungs are clear bilaterally. No focal consolidation, pleural effusion, or pneumothorax is identified. The cardiac silhouette is normal in size and configuration. The mediastinal contours are unremarkable.
    
    IMPRESSION: Normal chest radiograph. No acute cardiopulmonary abnormality.
    
    RECOMMENDATION: Clinical correlation recommended.
    """
    
    parser = RadiologyParser()
    report = parser.parse_report(sample_radiology_text)
    
    print("=== RADIOLOGY PARSER TEST ===")
    print(f"Document Type: {report.document_type}")
    print(f"Confidence: {report.confidence:.2f}")
    print(f"Sections Found: {list(report.sections.keys())}")
    print(f"Entities Found: {len(report.entities)}")
    print(f"Findings: {report.findings[:100]}...")
    print(f"Impression: {report.impression[:100]}...")
