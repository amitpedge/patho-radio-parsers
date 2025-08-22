#!/usr/bin/env python3

import io
import logging
from typing import Optional, Union
import subprocess
import tempfile
import os

logger = logging.getLogger(__name__)

class PDFProcessor:
    """PDF text extraction with multiple fallback methods"""
    
    def __init__(self):
        self.extraction_methods = [
            self._extract_with_pdftotext,
            self._extract_with_python_fallback
        ]
    
    def extract_text(self, pdf_content: Union[bytes, str]) -> str:
        """
        Extract text from PDF using multiple methods with fallbacks
        
        Args:
            pdf_content: PDF content as bytes or file path as string
            
        Returns:
            Extracted text content
        """
        if isinstance(pdf_content, str):
            return self._extract_from_file(pdf_content)
        else:
            return self._extract_from_bytes(pdf_content)
    
    def _extract_from_file(self, file_path: str) -> str:
        """Extract text from PDF file path"""
        try:
            result = subprocess.run(
                ['pdftotext', file_path, '-'],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0 and result.stdout.strip():
                logger.info(f"Successfully extracted text from {file_path} using pdftotext")
                return result.stdout
            else:
                logger.warning(f"pdftotext failed for {file_path}: {result.stderr}")
                return ""
                
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {e}")
            return ""
    
    def _extract_from_bytes(self, pdf_content: bytes) -> str:
        """Extract text from PDF bytes content"""
        for i, method in enumerate(self.extraction_methods, 1):
            try:
                logger.info(f"Trying extraction method {i}...")
                text = method(pdf_content)
                
                if text and len(text.strip()) > 50:  # Minimum viable text length
                    logger.info(f"Successfully extracted {len(text)} characters using method {i}")
                    return text
                else:
                    logger.warning(f"Method {i} returned insufficient text ({len(text) if text else 0} chars)")
                    
            except Exception as e:
                logger.warning(f"Method {i} failed: {e}")
                continue
        
        logger.error("All PDF extraction methods failed")
        return ""
    
    def _extract_with_pdftotext(self, pdf_content: bytes) -> str:
        """Extract text using pdftotext command line tool"""
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
            try:
                temp_file.write(pdf_content)
                temp_file.flush()
                
                result = subprocess.run(
                    ['pdftotext', temp_file.name, '-'],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                if result.returncode == 0:
                    return result.stdout
                else:
                    raise Exception(f"pdftotext failed: {result.stderr}")
                    
            finally:
                try:
                    os.unlink(temp_file.name)
                except:
                    pass
    
    def _extract_with_python_fallback(self, pdf_content: bytes) -> str:
        """Fallback extraction using Python libraries (if available)"""
        try:
            import PyPDF2
            
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_content))
            text = ""
            
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            
            return text
            
        except ImportError:
            logger.warning("PyPDF2 not available for fallback extraction")
            raise Exception("PyPDF2 not installed")
        except Exception as e:
            raise Exception(f"PyPDF2 extraction failed: {e}")
    
    def validate_extraction(self, text: str, min_length: int = 100) -> bool:
        """
        Validate that extracted text is meaningful
        
        Args:
            text: Extracted text to validate
            min_length: Minimum expected text length
            
        Returns:
            True if text appears valid
        """
        if not text or len(text.strip()) < min_length:
            return False
        
        medical_indicators = [
            'patient', 'test', 'result', 'normal', 'abnormal',
            'findings', 'impression', 'recommendation', 'date',
            'name', 'age', 'gender', 'report'
        ]
        
        text_lower = text.lower()
        indicator_count = sum(1 for indicator in medical_indicators if indicator in text_lower)
        
        return indicator_count >= 3

if __name__ == "__main__":
    processor = PDFProcessor()
    
    sample_pdf_path = "/home/ubuntu/attachments/d24bb133-db7d-43cf-ae33-9d83c926f88e/Star+Labs+Pathology.pdf"
    
    if os.path.exists(sample_pdf_path):
        print("=== PDF PROCESSOR TEST ===")
        text = processor.extract_text(sample_pdf_path)
        
        print(f"Extracted text length: {len(text)} characters")
        print(f"Text validation: {'PASS' if processor.validate_extraction(text) else 'FAIL'}")
        print(f"First 200 characters:\n{text[:200]}...")
        
        with open('/tmp/pdf_extracted_text.txt', 'w') as f:
            f.write(text)
        print("Extracted text saved to /tmp/pdf_extracted_text.txt")
        
    else:
        print(f"Sample PDF not found at {sample_pdf_path}")
        print("Testing with existing extracted text...")
        
        try:
            with open('/tmp/pathology_sample.txt', 'r') as f:
                existing_text = f.read()
            
            print(f"Validation of existing text: {'PASS' if processor.validate_extraction(existing_text) else 'FAIL'}")
            
        except FileNotFoundError:
            print("No sample text available for testing")
