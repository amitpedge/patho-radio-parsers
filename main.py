#!/usr/bin/env python3

import asyncio
import io
import json
import logging
import time
from typing import Dict, Any, Optional
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from pathology_parser import PathologyParser
from radiology_parser import RadiologyParser
from document_classifier import DocumentClassifier
from pdf_processor import PDFProcessor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Medical Report Parser API",
    description="API for parsing pathology and radiology reports",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pathology_parser = PathologyParser()
radiology_parser = RadiologyParser()
document_classifier = DocumentClassifier()
pdf_processor = PDFProcessor()

parsed_reports_cache = {}

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "Medical Report Parser API",
        "version": "1.0.0",
        "status": "healthy"
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "parsers": {
            "pathology": "ready",
            "radiology": "ready",
            "classifier": "ready",
            "pdf_processor": "ready"
        }
    }

@app.post("/parse-report")
async def parse_report(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
) -> JSONResponse:
    """
    Parse uploaded medical report (PDF or text)
    
    Args:
        file: Uploaded file (PDF or text format)
        
    Returns:
        Parsed report data in JSON format
    """
    start_time = time.time()
    
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        content = await file.read()
        logger.info(f"Processing file: {file.filename} ({len(content)} bytes)")
        
        if file.filename.lower().endswith('.pdf'):
            text = pdf_processor.extract_text(content)
            if not pdf_processor.validate_extraction(text):
                raise HTTPException(
                    status_code=422, 
                    detail="Failed to extract meaningful text from PDF"
                )
        else:
            text = content.decode('utf-8')
        
        doc_type, classification_confidence = document_classifier.classify_document(text)
        logger.info(f"Classified as {doc_type} with confidence {classification_confidence:.2f}")
        
        if doc_type == "pathology":
            parsed_report = pathology_parser.parse_report(text)
            result = json.loads(pathology_parser.to_json(parsed_report))
        elif doc_type == "radiology":
            parsed_report = radiology_parser.parse_report(text)
            result = json.loads(radiology_parser.to_json(parsed_report))
        else:
            logger.warning(f"Unknown document type, trying pathology parser first")
            try:
                parsed_report = pathology_parser.parse_report(text)
                result = json.loads(pathology_parser.to_json(parsed_report))
                if parsed_report.confidence < 0.5:
                    radiology_report = radiology_parser.parse_report(text)
                    if radiology_report.confidence > parsed_report.confidence:
                        result = json.loads(radiology_parser.to_json(radiology_report))
            except Exception:
                parsed_report = radiology_parser.parse_report(text)
                result = json.loads(radiology_parser.to_json(parsed_report))
        
        processing_time = time.time() - start_time
        result['processing_metadata'] = {
            'filename': file.filename,
            'file_size_bytes': len(content),
            'processing_time_seconds': round(processing_time, 3),
            'classification_type': doc_type,
            'classification_confidence': round(classification_confidence, 3),
            'text_length': len(text)
        }
        
        report_id = f"report_{int(time.time())}"
        parsed_reports_cache[report_id] = result
        result['report_id'] = report_id
        
        logger.info(f"Successfully parsed {file.filename} in {processing_time:.3f}s")
        
        return JSONResponse(content=result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error parsing report: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/report/{report_id}")
async def get_report(report_id: str):
    """Retrieve cached parsed report by ID"""
    if report_id not in parsed_reports_cache:
        raise HTTPException(status_code=404, detail="Report not found")
    
    return JSONResponse(content=parsed_reports_cache[report_id])

@app.post("/classify-document")
async def classify_document_endpoint(file: UploadFile = File(...)):
    """
    Classify document type without full parsing
    
    Args:
        file: Uploaded file to classify
        
    Returns:
        Document classification result
    """
    try:
        content = await file.read()
        
        if file.filename.lower().endswith('.pdf'):
            text = pdf_processor.extract_text(content)
        else:
            text = content.decode('utf-8')
        
        doc_type, confidence = document_classifier.classify_document(text)
        details = document_classifier.get_classification_details(text)
        
        return JSONResponse(content={
            'filename': file.filename,
            'document_type': doc_type,
            'confidence': round(confidence, 3),
            'details': details
        })
        
    except Exception as e:
        logger.error(f"Error classifying document: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
async def get_stats():
    """Get API usage statistics"""
    return {
        'cached_reports': len(parsed_reports_cache),
        'cache_keys': list(parsed_reports_cache.keys())[-10:],  # Last 10 reports
        'uptime_seconds': time.time() - start_time if 'start_time' in globals() else 0
    }

if __name__ == "__main__":
    start_time = time.time()
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
