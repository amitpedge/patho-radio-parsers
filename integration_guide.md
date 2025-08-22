# Medical Report Parser - Integration Guide

## 🚀 **Quick Start**

### 1. Install Dependencies
```bash
cd medical_report_parser
python install_dependencies.py
```

### 2. Start the Server
```bash
python start_api.py
```

### 3. Test the API
```bash
python test_comprehensive_fixed.py
```

## 📡 **API Endpoints**

### Health Check
```http
GET /health
```
**Response:**
```json
{
  "status": "healthy",
  "timestamp": 1755860182.5046356,
  "parsers": {
    "pathology": "ready",
    "radiology": "ready", 
    "classifier": "ready",
    "pdf_processor": "ready"
  }
}
```

### Parse Report
```http
POST /parse-report
Content-Type: multipart/form-data
```
**Request:**
- `file`: PDF or text file (pathology/radiology report)

**Response:**
```json
{
  "document_type": "pathology",
  "confidence": 1.0,
  "patient_info": {
    "name": "Mrs. SANCHIT JAIN",
    "age": "25",
    "gender": "Male",
    "patient_id": "022108300011",
    "barcode_no": "10071501",
    "referred_by": "Dr. STAR HEALTH INS",
    "registration_no": "Registered",
    "registered_date": "06/Sep/2021 10:37AM",
    "analyzed_date": "06/Sep/2021 12:39PM",
    "reported_date": "06/Sep/2021 12:39PM"
  },
  "tests": [
    {
      "category": "HAEMATOLOGY",
      "test_name": "TOTAL LEUCOCYTE COUNT",
      "result": "9700",
      "unit": "/cu.mm",
      "reference_range": "4000 - 11000",
      "status": "TestStatus.NORMAL",
      "raw_text": "TOTAL LEUCOCYTE COUNT 9700 /cu.mm 4000 - 11000"
    }
  ],
  "parsing_errors": []
}
```

## 🔧 **Remix Frontend Integration**

### File Upload Component
```typescript
// components/ReportUploader.tsx
import { useState } from 'react';

interface ParsedReport {
  document_type: string;
  confidence: number;
  patient_info: PatientInfo;
  tests: TestResult[];
  parsing_errors: string[];
}

export function ReportUploader() {
  const [file, setFile] = useState<File | null>(null);
  const [parsedData, setParsedData] = useState<ParsedReport | null>(null);
  const [loading, setLoading] = useState(false);

  const handleUpload = async () => {
    if (!file) return;
    
    setLoading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch('/api/parse-report', {
        method: 'POST',
        body: formData,
      });
      
      const result = await response.json();
      setParsedData(result);
    } catch (error) {
      console.error('Upload failed:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <input 
        type="file" 
        accept=".pdf,.txt"
        onChange={(e) => setFile(e.target.files?.[0] || null)}
      />
      <button onClick={handleUpload} disabled={!file || loading}>
        {loading ? 'Processing...' : 'Parse Report'}
      </button>
      
      {parsedData && (
        <ReportResults data={parsedData} />
      )}
    </div>
  );
}
```

### Backend Route (Remix)
```typescript
// app/routes/api.parse-report.tsx
import { ActionFunction, json } from '@remix-run/node';

export const action: ActionFunction = async ({ request }) => {
  const formData = await request.formData();
  const file = formData.get('file') as File;
  
  if (!file) {
    return json({ error: 'No file provided' }, { status: 400 });
  }

  // Forward to your parser API
  const parserFormData = new FormData();
  parserFormData.append('file', file);
  
  const response = await fetch('YOUR_PARSER_API_URL/parse-report', {
    method: 'POST',
    body: parserFormData,
  });
  
  const result = await response.json();
  return json(result);
};
```

## 🏥 **Data Models**

### TypeScript Interfaces
```typescript
interface PatientInfo {
  name: string;
  age: string;
  gender: string;
  patient_id: string;
  barcode_no: string;
  referred_by: string;
  registration_no: string;
  registered_date: string;
  analyzed_date: string;
  reported_date: string;
}

interface TestResult {
  category: string;
  test_name: string;
  result: string;
  unit: string;
  reference_range: string;
  status: 'normal' | 'high' | 'low' | 'unknown';
  raw_text: string;
}

interface ParsedReport {
  document_type: 'pathology' | 'radiology';
  confidence: number;
  patient_info: PatientInfo;
  tests: TestResult[];
  parsing_errors: string[];
}
```

## 🚀 **Deployment Options**

### Option 1: Separate Microservice
Deploy the FastAPI parser as a separate service and call it from your Remix backend.

### Option 2: Integrated Backend
Include the parsing logic directly in your Remix backend using Python subprocess calls.

### Option 3: Serverless Functions
Deploy individual parsers as serverless functions (AWS Lambda, Vercel Functions).

## 📊 **Performance Optimization**

### Caching Strategy
```python
# Add Redis caching for repeated reports
import redis
import hashlib

def get_cache_key(file_content: bytes) -> str:
    return hashlib.md5(file_content).hexdigest()

def parse_with_cache(file_content: bytes):
    cache_key = get_cache_key(file_content)
    cached_result = redis_client.get(cache_key)
    
    if cached_result:
        return json.loads(cached_result)
    
    result = parser.parse_report(file_content)
    redis_client.setex(cache_key, 3600, json.dumps(result))  # 1 hour cache
    return result
```

### Background Processing
```python
# For large files, use background tasks
from fastapi import BackgroundTasks

@app.post("/parse-report-async")
async def parse_report_async(background_tasks: BackgroundTasks, file: UploadFile):
    task_id = str(uuid.uuid4())
    background_tasks.add_task(process_report_background, task_id, file)
    return {"task_id": task_id, "status": "processing"}

@app.get("/parse-status/{task_id}")
async def get_parse_status(task_id: str):
    # Check task status and return results when ready
    pass
```

## 🔍 **Error Handling**

### Common Error Scenarios
1. **Unsupported file format**: Return clear error message
2. **Corrupted PDF**: Attempt OCR fallback
3. **No text extracted**: Return structured error with suggestions
4. **Low confidence parsing**: Include confidence score in response
5. **Large file timeout**: Implement streaming or background processing

### Error Response Format
```json
{
  "error": "parsing_failed",
  "message": "Unable to extract text from PDF",
  "suggestions": [
    "Ensure the PDF is not password protected",
    "Try uploading a higher quality scan",
    "Convert to text format if possible"
  ],
  "confidence": 0.2
}
```

## 🧪 **Testing Strategy**

### Unit Tests
```bash
python test_comprehensive_fixed.py
```

### Integration Tests
```bash
python test_parser.py
```

### Performance Tests
```bash
python -c "
from pathology_parser import PathologyParser
import time
parser = PathologyParser()
# Test with various file sizes
"
```

## 📈 **Monitoring & Analytics**

### Key Metrics to Track
- **Parsing accuracy** by document type
- **Processing time** by file size
- **Error rates** and common failure patterns
- **API response times**
- **User satisfaction** with extracted data quality

### Logging Setup
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('parser.log'),
        logging.StreamHandler()
    ]
)
```

This integration guide provides everything needed to successfully integrate the medical report parser with your existing Remix application.
