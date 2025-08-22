import re
import json
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from enum import Enum
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestStatus(Enum):
    NORMAL = "normal"
    HIGH = "high"
    LOW = "low"
    CRITICAL = "critical"
    UNKNOWN = "unknown"

@dataclass
class PatientInfo:
    name: Optional[str] = None
    age: Optional[str] = None
    gender: Optional[str] = None
    patient_id: Optional[str] = None
    barcode_no: Optional[str] = None
    referred_by: Optional[str] = None
    registration_no: Optional[str] = None
    registered_date: Optional[str] = None
    analyzed_date: Optional[str] = None
    reported_date: Optional[str] = None

@dataclass
class TestResult:
    category: str
    test_name: str
    result: str
    unit: Optional[str] = None
    reference_range: Optional[str] = None
    status: TestStatus = TestStatus.UNKNOWN
    raw_text: Optional[str] = None

@dataclass
class ParsedReport:
    document_type: str = "pathology"
    confidence: float = 0.0
    patient_info: PatientInfo = None
    tests: List[TestResult] = None
    raw_sections: Dict[str, str] = None
    parsing_errors: List[str] = None

    def __post_init__(self):
        if self.patient_info is None:
            self.patient_info = PatientInfo()
        if self.tests is None:
            self.tests = []
        if self.raw_sections is None:
            self.raw_sections = {}
        if self.parsing_errors is None:
            self.parsing_errors = []

class PathologyParser:
    def __init__(self):
        self.medical_abbreviations = {
            'HB': 'HAEMOGLOBIN',
            'RBC': 'RED BLOOD CELLS',
            'WBC': 'WHITE BLOOD CELLS',
            'CBC': 'COMPLETE BLOOD COUNT',
            'ESR': 'ERYTHROCYTE SEDIMENTATION RATE',
            'PCV': 'PACKED CELL VOLUME',
            'MCV': 'MEAN CORPUSCULAR VOLUME',
            'MCH': 'MEAN CORPUSCULAR HEMOGLOBIN',
            'MCHC': 'MEAN CORPUSCULAR HEMOGLOBIN CONCENTRATION',
            'RDW': 'RED CELL DISTRIBUTION WIDTH',
            'MPV': 'MEAN PLATELET VOLUME',
            'PDW': 'PLATELET DISTRIBUTION WIDTH'
        }
        
        self.unit_patterns = {
            r'/cu\.?mm': '/cu.mm',
            r'g/dL': 'g/dL',
            r'/L': '/L',
            r'%': '%',
            r'Fl': 'fL',
            r'Pg': 'pg',
            r'gm/dl': 'g/dL',
            r'Lac/cu\.?mm': 'x10³/cu.mm',
            r'µm3': 'fL',
            r'mm/hour': 'mm/hr'
        }
        
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Compile frequently used regex patterns for better performance"""
        self.patterns = {
            'patient_name': re.compile(r'Name:\s*\n?(.+?)(?:\n|Age)', re.IGNORECASE | re.DOTALL),
            'age_gender': re.compile(r'Age/Gender:\s*(\d+)\s*Y/(\w+)', re.IGNORECASE),
            'patient_id': re.compile(r'Patient ID:\s*\n?(\w+)', re.IGNORECASE),
            'barcode': re.compile(r'BacodeNo:\s*(\w+)', re.IGNORECASE),
            'referred_by': re.compile(r'Referred By:\s*(.+?)(?:\n|$)', re.IGNORECASE),
            'registration_no': re.compile(r'Registration No\.:\s*\n?(\w+)', re.IGNORECASE),
            'dates': re.compile(r'(\d{2}/\w{3}/\d{4}\s+\d{1,2}:\d{2}[AP]M)', re.IGNORECASE),
            'test_category': re.compile(r'^([A-Z][A-Z\s]+)$', re.MULTILINE),
            'test_value_pattern': re.compile(r'(\d+\.?\d*)\s*([a-zA-Z/%µ\.]+)?\s*(\d+\.?\d*\s*-\s*\d+\.?\d*)?'),
            'reference_range': re.compile(r'(\d+\.?\d*)\s*-\s*(\d+\.?\d*)'),
            'numeric_value': re.compile(r'^\d+\.?\d*$')
        }
    
    def parse_patient_info(self, text: str) -> PatientInfo:
        """Extract patient demographic information"""
        patient_info = PatientInfo()
        
        try:
            name_match = self.patterns['patient_name'].search(text)
            if name_match:
                patient_info.name = name_match.group(1).strip()
            
            age_gender_match = self.patterns['age_gender'].search(text)
            if age_gender_match:
                patient_info.age = age_gender_match.group(1)
                patient_info.gender = age_gender_match.group(2)
            
            patient_id_match = self.patterns['patient_id'].search(text)
            if patient_id_match:
                patient_info.patient_id = patient_id_match.group(1)
            
            barcode_match = self.patterns['barcode'].search(text)
            if barcode_match:
                patient_info.barcode_no = barcode_match.group(1)
            
            referred_match = self.patterns['referred_by'].search(text)
            if referred_match:
                patient_info.referred_by = referred_match.group(1).strip()
            
            reg_match = self.patterns['registration_no'].search(text)
            if reg_match:
                patient_info.registration_no = reg_match.group(1)
            
            dates = self.patterns['dates'].findall(text)
            if len(dates) >= 3:
                patient_info.registered_date = dates[0]
                patient_info.analyzed_date = dates[1]
                patient_info.reported_date = dates[2]
                
        except Exception as e:
            logger.error(f"Error parsing patient info: {e}")
        
        return patient_info
    
    def normalize_test_name(self, test_name: str) -> str:
        """Normalize test names using medical abbreviations"""
        test_name = test_name.strip().upper()
        
        for abbrev, full_name in self.medical_abbreviations.items():
            if abbrev in test_name:
                test_name = test_name.replace(abbrev, full_name)
        
        return test_name
    
    def normalize_unit(self, unit: str) -> str:
        """Normalize units to standard format"""
        if not unit:
            return None
            
        unit = unit.strip()
        for pattern, normalized in self.unit_patterns.items():
            if re.match(pattern, unit, re.IGNORECASE):
                return normalized
        
        return unit
    
    def determine_test_status(self, result: str, reference_range: str) -> TestStatus:
        """Determine if test result is normal, high, or low"""
        try:
            if not result or not reference_range:
                return TestStatus.UNKNOWN
            
            result_match = self.patterns['numeric_value'].match(result.strip())
            if not result_match:
                return TestStatus.UNKNOWN
            
            result_value = float(result)
            
            range_match = self.patterns['reference_range'].search(reference_range)
            if not range_match:
                return TestStatus.UNKNOWN
            
            min_val = float(range_match.group(1))
            max_val = float(range_match.group(2))
            
            if result_value < min_val:
                return TestStatus.LOW
            elif result_value > max_val:
                return TestStatus.HIGH
            else:
                return TestStatus.NORMAL
                
        except (ValueError, AttributeError) as e:
            logger.warning(f"Could not determine test status: {e}")
            return TestStatus.UNKNOWN
    
    def extract_test_results_tabular(self, text: str) -> List[TestResult]:
        """Extract test results using improved tabular parsing approach"""
        tests = []
        lines = [line.strip() for line in text.split('\n')]
        
        test_mappings = [
            {
                'patterns': ['TOTAL LEUCOCYTE COUNT'],
                'category': 'HAEMATOLOGY',
                'name': 'TOTAL LEUCOCYTE COUNT'
            },
            {
                'patterns': ['HB', 'HAEMOGLOBIN'],
                'category': 'COMPLETE BLOOD COUNT (CBC)',
                'name': 'HAEMOGLOBIN'
            },
            {
                'patterns': ['RBC'],
                'category': 'COMPLETE BLOOD COUNT (CBC)',
                'name': 'RED BLOOD CELLS'
            },
            {
                'patterns': ['PCV'],
                'category': 'COMPLETE BLOOD COUNT (CBC)',
                'name': 'PACKED CELL VOLUME'
            },
            {
                'patterns': ['MCV'],
                'category': 'COMPLETE BLOOD COUNT (CBC)',
                'name': 'MEAN CORPUSCULAR VOLUME'
            },
            {
                'patterns': ['MCH'],
                'category': 'COMPLETE BLOOD COUNT (CBC)',
                'name': 'MEAN CORPUSCULAR HEMOGLOBIN'
            },
            {
                'patterns': ['MCHC'],
                'category': 'COMPLETE BLOOD COUNT (CBC)',
                'name': 'MEAN CORPUSCULAR HEMOGLOBIN CONCENTRATION'
            },
            {
                'patterns': ['R.D.W', 'RDW'],
                'category': 'COMPLETE BLOOD COUNT (CBC)',
                'name': 'RED CELL DISTRIBUTION WIDTH'
            },
            {
                'patterns': ['NEUTROPHILS'],
                'category': 'DIFFERENTIAL LEUCOCYTE COUNT',
                'name': 'NEUTROPHILS'
            },
            {
                'patterns': ['LYMPHOCYTES'],
                'category': 'DIFFERENTIAL LEUCOCYTE COUNT',
                'name': 'LYMPHOCYTES'
            },
            {
                'patterns': ['MONOCYTES'],
                'category': 'DIFFERENTIAL LEUCOCYTE COUNT',
                'name': 'MONOCYTES'
            },
            {
                'patterns': ['EOSINOPHILS'],
                'category': 'DIFFERENTIAL LEUCOCYTE COUNT',
                'name': 'EOSINOPHILS'
            },
            {
                'patterns': ['PLATELET COUNT'],
                'category': 'PLATELET ANALYSIS',
                'name': 'PLATELET COUNT'
            },
            {
                'patterns': ['MPV'],
                'category': 'PLATELET ANALYSIS',
                'name': 'MEAN PLATELET VOLUME'
            },
            {
                'patterns': ['PDW'],
                'category': 'PLATELET ANALYSIS',
                'name': 'PLATELET DISTRIBUTION WIDTH'
            },
            {
                'patterns': ['ESR', 'ERYTHROCYTE SEDIMENTATION RATE'],
                'category': 'HAEMATOLOGY',
                'name': 'ERYTHROCYTE SEDIMENTATION RATE'
            },
            {
                'patterns': ['BASOPHILS'],
                'category': 'DIFFERENTIAL LEUCOCYTE COUNT',
                'name': 'BASOPHILS'
            }
        ]
        
        for test_mapping in test_mappings:
            for pattern in test_mapping['patterns']:
                test_line_idx = None
                for i, line in enumerate(lines):
                    line_upper = line.upper()
                    if pattern in line_upper:
                        if any(skip in line_upper for skip in ['DIFFERENTIAL', 'COMPLETE BLOOD COUNT', 'TEST NAME', 'RESULT', 'UNIT', 'BIOLOGICAL', 'HAEMATOLOGY']):
                            continue
                        if pattern == 'PLATELET COUNT' and line_upper.strip() != 'PLATELET COUNT':
                            continue
                        if pattern == 'ESR' and 'ESR AUTOMATED' in line_upper:
                            test_line_idx = i
                            break
                        if pattern == 'ERYTHROCYTE SEDIMENTATION RATE' and 'ERYTHROCYTE SEDIMENTATION RATE' in line_upper:
                            test_line_idx = i
                            break
                        if pattern not in ['ESR', 'ERYTHROCYTE SEDIMENTATION RATE']:
                            test_line_idx = i
                            break
                
                if test_line_idx is not None:
                    result, unit, reference = self._extract_tabular_values(lines, test_line_idx, pattern)
                    
                    if result:
                        status = self.determine_test_status(result, reference)
                        
                        test_result = TestResult(
                            category=test_mapping['category'],
                            test_name=test_mapping['name'],
                            result=result,
                            unit=unit,
                            reference_range=reference,
                            status=status,
                            raw_text=f"{pattern} {result} {unit or ''} {reference or ''}".strip()
                        )
                        
                        tests.append(test_result)
                        logger.info(f"Extracted: {test_mapping['name']} = {result} {unit or ''} (ref: {reference or 'N/A'})")
                        break  # Found this test, move to next mapping
        
        return tests
    
    def _extract_tabular_values(self, lines: List[str], test_idx: int, test_pattern: str) -> Tuple[str, str, str]:
        """Extract result, unit, and reference range from tabular format"""
        result = None
        unit = None
        reference = None
        
        if test_pattern == 'ERYTHROCYTE SEDIMENTATION RATE':
            esr_match = re.search(r'ERYTHROCYTE SEDIMENTATION RATE \(ESR\)\s+(\d+)', lines[test_idx])
            if esr_match:
                result = esr_match.group(1)
                unit = 'mm/hour'
                reference = '0-20'
                return result, unit, reference
        
        search_window = 20
        start_idx = max(0, test_idx - 3)
        end_idx = min(len(lines), test_idx + search_window)
        
        potential_results = []
        potential_units = []
        potential_references = []
        
        for i in range(start_idx, end_idx):
            line = lines[i].strip()
            if not line:
                continue
            
            if re.match(r'^\d+\.?\d*$', line):
                potential_results.append((line, abs(i - test_idx)))
            
            elif re.match(r'^[/%µa-zA-Z\.\-/]+$', line) and len(line) <= 20:
                potential_units.append((line, abs(i - test_idx)))
            
            elif re.search(r'(\d+\.?\d*)\s*-\s*(\d+\.?\d*)', line):
                potential_references.append((line, abs(i - test_idx)))
        
        if potential_results:
            potential_results.sort(key=lambda x: x[1])
            result = potential_results[0][0]
        
        if potential_units:
            potential_units.sort(key=lambda x: x[1])
            common_units = ['%', 'g/dL', '/L', 'Fl', 'Pg', 'gm/dl', '/cu.mm', 'µm3', 'mm/hour', 'Lac/cu.mm']
            for unit_candidate, distance in potential_units:
                if any(common in unit_candidate for common in common_units):
                    unit = unit_candidate
                    break
            if not unit and potential_units:
                unit = potential_units[0][0]
        
        if potential_references:
            potential_references.sort(key=lambda x: x[1])
            reference = potential_references[0][0]
        
        return result, unit, reference
    
    def parse_report(self, text: str) -> ParsedReport:
        """Main parsing method for pathology reports"""
        logger.info("Starting pathology report parsing...")
        
        parsed_report = ParsedReport()
        
        try:
            parsed_report.patient_info = self.parse_patient_info(text)
            
            parsed_report.tests = self.extract_test_results_tabular(text)
            
            parsed_report.raw_sections = {
                "full_text": text,
                "total_lines": len(text.split('\n'))
            }
            
            confidence_factors = []
            if parsed_report.patient_info.name:
                confidence_factors.append(0.2)
            if parsed_report.patient_info.patient_id:
                confidence_factors.append(0.1)
            if len(parsed_report.tests) > 0:
                confidence_factors.append(0.6)
            if len(parsed_report.tests) > 5:
                confidence_factors.append(0.1)
            
            parsed_report.confidence = sum(confidence_factors)
            
            logger.info(f"Parsing completed. Extracted {len(parsed_report.tests)} tests with confidence {parsed_report.confidence}")
            
        except Exception as e:
            error_msg = f"Error during parsing: {str(e)}"
            logger.error(error_msg)
            parsed_report.parsing_errors.append(error_msg)
            parsed_report.confidence = 0.0
        
        return parsed_report
    
    def to_json(self, parsed_report: ParsedReport) -> str:
        """Convert parsed report to JSON format"""
        return json.dumps(asdict(parsed_report), indent=2, default=str)
