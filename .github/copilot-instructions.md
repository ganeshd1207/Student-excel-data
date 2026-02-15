# Student Management System - AI Coding Guide

## Project Overview
FastAPI-based student management system that processes student marks from Excel files, calculates pass/fail status, generates filtered reports, and emails them via Outlook.

## Architecture

### Data Flow
1. **Excel Upload** → `upload_excel.py` → Parse sheets → Validate & deduplicate → Store in DB
2. **Report Generation** → `report_service.py` → Filter data → Return formatted records
3. **Email Pipeline** → `email_service.py` → Outlook SMTP → Log status to `EmailLog` table

### Key Components

| Component | File | Purpose |
|-----------|------|---------|
| **Models** | `database_model.py` | 3 tables: `student_personal_details`, `academic_details`, `email_log` |
| **Routes** | `upload_excel.py` | 5 endpoints: upload, reports, export, email-report, email-logs |
| **Services** | `report_service.py`, `email_service.py` | Business logic isolation |
| **DB** | `database.py` | PostgreSQL connection & session management |

## Database Schema

### student_personal_details
- `student_id` (PK): Integer
- `student_name`: String
- `email`: String (unique)

### academic_details
- `id` (PK): Integer
- `student_id` (FK): References student_personal_details
- `exam`: String
- `maths`, `science`, `english`, `social`: Integer (0-100)
- `result`: String (PASS/FAIL) - auto-calculated

**Pass/Fail Logic**: FAIL if ANY subject < 40, else PASS

### email_log
- `id` (PK): Integer
- `recipient_email`, `subject`: String
- `status`: String (PENDING|SENT|FAILED)
- `error_message`: String (nullable)
- `created_at`, `sent_at`: DateTime

## API Endpoints

### POST `/api/upload-excel`
Upload Excel with "Student Details" and "Student Marks" sheets. Skips duplicate student records, deletes old marks, auto-calculates pass/fail.

### GET `/api/reports?student_name=X&exam=Y&result=Z`
Returns filtered report data with student_id, student_name, exam, marks, result.

### GET `/api/export-report?student_name=X&exam=Y&result=Z`
Downloads filtered report as Excel file.

### POST `/api/email-report?recipient_email=X&student_name=Y&exam=Z&result=W`
Generates report, exports to Excel, emails via Outlook, logs status.

### GET `/api/email-logs?status=SENT`
View email delivery logs; filter by SENT/FAILED/PENDING.

## Workflows

### Adding Filters
1. Modify `/api/reports` query in `upload_excel.py`
2. Add filter condition in `report_service.get_filtered_reports()` using SQLAlchemy's `.filter(and_())`
3. Update documentation

### Fixing Pass/Fail Logic
- Change threshold in `upload_excel.py` line ~70: `if row["subject"] < 40`
- Only affects new uploads (old marks deleted on each upload)

### Email Configuration
Set environment variables before running:
```
OUTLOOK_EMAIL=your_email@outlook.com
OUTLOOK_PASSWORD=your_app_password
```
Uses Outlook SMTP (smtp.office365.com:587) with TLS.

## Testing Commands
```bash
# Health check
curl http://localhost:8000/

# Upload Excel
curl -X POST http://localhost:8000/api/upload-excel -F file=@data.xlsx

# Get all reports
curl http://localhost:8000/api/reports

# Filter by student name
curl "http://localhost:8000/api/reports?student_name=John"

# Export filtered report
curl "http://localhost:8000/api/export-report?result=FAIL" -o report.xlsx

# Email report
curl -X POST "http://localhost:8000/api/email-report?recipient_email=user@outlook.com&result=PASS"

# Check email logs
curl http://localhost:8000/api/email-logs?status=SENT
```

## Key Patterns

- **Error Handling**: HTTPException with rollback on DB errors
- **Filtering**: SQLAlchemy `.filter(and_(*filters))` for multi-condition queries
- **File Handling**: Create `reports/` dir auto-created via `os.makedirs`
- **Transactions**: Explicit `db.commit()` after writes; `db.rollback()` on errors
- **Logging**: EmailLog auto-populated in `email_service.send_email_with_attachment()`

## Critical File Relationships

- `upload_excel.py` imports `report_service`, `email_service` (must export instances)
- `email_service.py` updates `EmailLog` via DB session
- `report_service.py` queries `Student_Details` + `Student_marks` with JOIN
- All routes require `db: Session = Depends(get_db)` dependency

## Common Issues

- **"No records found"**: Check Excel column names match code (case-sensitive: `student_id`, `student_name`, `exam`, `maths`, `science`, `english`, `social`)
- **Email fails silently**: Check `email_logs` endpoint for error details; verify Outlook credentials & 2FA app passwords
- **Duplicate students**: Code skips inserts; check `student_personal_details` for existing records
- **Connection pooling**: PostgreSQL URL format must be exact: `postgresql://user:password@host:port/db`
