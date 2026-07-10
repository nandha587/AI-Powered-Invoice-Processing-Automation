# AI-Powered Invoice Processing Automation System

A production-ready automation system that ingests invoice PDF documents, processes them using OpenCV and Tesseract OCR, parses invoice data using an LLM (OpenAI GPT-4o with regex-based fallbacks), stores records in a relational database, and triggers RPA automation to register the invoice in an ERP ledger.

---

## 🏗️ Architecture Diagrams

### 1. System Architecture
```mermaid
graph TD
    classDef border stroke:#333,stroke-width:2px;
    
    subgraph Frontend_Tier [React Dashboard Container]
        Dash[React Web Dashboard]
    end
    
    subgraph Backend_Tier [FastAPI Web Service]
        API[REST API Endpoints]
        Sec[JWT Authentication & Auth Guards]
        Proc[Core Pipeline Orchestration]
        
        subgraph Processing_Engine [Extraction Pipeline]
            OCR[OpenCV Preprocessing & pytesseract]
            PDF[pypdf Digital Extraction]
            LLM[AI Extraction & Regex Parser]
            Val[Rule-Based Validator]
        end
        
        subgraph Integrations [ERP Automation Services]
            RPA[RPA Trigger System]
            Rep[CSV/Excel/PDF Report Gen]
        end
    end
    
    subgraph Data_Tier [Persistence & OS Systems]
        DB[(PostgreSQL / SQLite)]
        Disk[(Monitored Storage / Exceptions)]
        ERP[Mock ERP / ERP API]
    end

    Dash <-->|HTTP / JSON + JWT| API
    API --> Sec
    API --> Proc
    
    Proc --> PDF
    Proc --> OCR
    Proc --> LLM
    Proc --> Val
    
    Proc --> DB
    Proc --> RPA
    Proc --> Rep
    
    RPA -->|HTTP Post / pyautogui| ERP
    Rep --> Disk
```

### 2. Processing Pipeline Sequence
```mermaid
sequenceDiagram
    autonumber
    actor User as Dashboard User
    participant API as API Controller
    participant Proc as Pipeline Processor
    participant OCR as OCR Preprocessing
    participant LLM as AI Extractor
    participant DB as Repository DB
    participant ERP as ERP System

    User->>API: Post /upload (Invoice PDF)
    API->>Proc: process_invoice_file(file_path)
    
    alt PDF has Digital Text
        Proc->>Proc: Extract text directly (pypdf)
    else PDF is Scanned Image
        Proc->>OCR: Preprocess image & Run Tesseract
        OCR-->>Proc: Return Raw OCR Text
    end
    
    Proc->>LLM: extract_invoice_fields(text)
    LLM-->>Proc: Return JSON Data (16 Fields)
    
    Proc->>Proc: validate_invoice_data() & Check Duplicates
    
    alt Invalid Invoice (Validation Failed)
        Proc->>DB: Save failure to exceptions table
        Proc->>Proc: Move PDF to exceptions/ directory
        Proc-->>API: Return Failure JSON
        API-->>User: Show Validation Warning on UI
    else Valid Invoice (Success)
        Proc->>DB: Create Vendor & Save Invoice (Pending status)
        Proc->>ERP: Trigger RPA entry (post to ERP API)
        alt ERP Entry Success
            ERP-->>Proc: Return Transaction ID
            Proc->>DB: Update Invoice Status (Processed)
            Proc-->>API: Return Success JSON
            API-->>User: Render Processed Status
        else ERP Entry Failure
            ERP-->>Proc: Throw Error
            Proc->>DB: Update Invoice Status (Failed)
            Proc->>DB: Save failure to exceptions table
            Proc->>Proc: Capture Screen & Move PDF to exceptions/
            Proc-->>API: Return RPA Error JSON
            API-->>User: Render Failed Status
        end
    end
```

### 3. Entity-Relationship (ER) Diagram
```mermaid
erDiagram
    VENDORS {
        int vendor_id PK
        string vendor_name UK
        string gst
        string email
        string phone
    }
    INVOICES {
        int invoice_id PK
        int vendor_id FK
        string invoice_number
        date invoice_date
        float amount
        string currency
        string status
        float confidence
        datetime created_at
    }
    EXCEPTIONS {
        int exception_id PK
        string invoice_number
        string reason
        text ocr_text
        datetime created_at
    }
    LOGS {
        int log_id PK
        string step
        string status
        string message
        datetime timestamp
    }

    VENDORS ||--o{ INVOICES : "issues"
```

---

## 🛠️ Tech Stack & Requirements

- **Python 3.11 / 3.12**
- **Node.js 20+**
- **Tesseract OCR Engine**
- **Poppler** (Optional: for PDF to Image conversion, fallback handles searchable PDFs natively)
- **Docker & Docker Compose**

---

## 🚀 Installation & Local Run Guide

### 1. External System Requirements (Windows OS)
To set up Tesseract OCR:
```powershell
# Open PowerShell as Administrator and run:
winget install UB-Mannheim.TesseractOCR
```
*Note: Make sure Tesseract is located at `C:\Program Files\Tesseract-OCR\tesseract.exe` or update `TESSERACT_CMD` inside your `.env`.*

### 2. Backend Setup
1. Open a terminal in the root directory:
   ```bash
   # Create and activate virtual environment
   python -m venv .venv
   .venv\Scripts\activate

   # Install dependencies
   pip install -r backend/requirements.txt
   ```
2. Set up environment config:
   - File `.env` is pre-configured with SQLite and mock settings.
   - Set your real `OPENAI_API_KEY` to enable GPT-4o extraction.
3. Pre-generate test invoices:
   ```bash
   python backend/utils/generate_samples.py
   ```
4. Run FastAPI Server:
   ```bash
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
   ```
   - Swagger documentation is available at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup
1. Open a separate terminal:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
2. Access the dashboard at `http://localhost:5173`.
   - **Username**: `admin`
   - **Password**: `adminpassword`

---

## 🧪 Testing

Run backend tests verifying OCR, database schemas, duplicate detection, and APIs:
```bash
.venv\Scripts\python -m pytest
```

---

## 🐳 Docker Deployment (Production Setup)

1. Open your terminal in the root directory.
2. Build and launch services using Docker Compose:
   ```bash
   docker-compose -f docker/docker-compose.yml up --build -d
   ```
3. Docker Compose launches:
   - **PostgreSQL Database** (`port 5432`)
   - **Redis Cache** (`port 6379`)
   - **FastAPI Backend** (`port 8000`)
   - **React Dashboard** served via **Nginx** (`port 80`)
