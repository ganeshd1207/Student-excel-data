from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Query
from fastapi.responses import FileResponse
import pandas as pd
from sqlalchemy.orm import Session
from typing import Optional
from database import get_db
from database_model import Student_Details, Student_marks, EmailLog
from report_service import report_service
from email_service import email_service


router = APIRouter()


@router.post("/upload-excel")
def upload_excel(document: UploadFile = File(...), db: Session = Depends(get_db)):

    # Validate file
    if not document.filename.endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only Excel files are allowed")

    try:
        # Read Excel
        excel_file = pd.ExcelFile(document.file)
        
        if "Student Details" not in excel_file.sheet_names or "Student Marks" not in excel_file.sheet_names:
            raise HTTPException(
                status_code=400,
                detail="Excel must contain 'Student Details' and 'Student Marks' sheets"
            )
        #to convert excel file to dataframe
        converted_student_tb = pd.read_excel(excel_file, sheet_name="Student Details")
        converted_marks_tb = pd.read_excel(excel_file, sheet_name="Student Marks")
        print(converted_student_tb) 
        print(converted_marks_tb)

        # Insert Student Details (skip duplicates)
        inserted_count = 0
        for _, row in converted_student_tb.iterrows():
            #Skip duplicate student records based on student_id
            student_exists = db.query(Student_Details).filter(
                Student_Details.student_id == row["student_id"]
            ).first()

            if student_exists:
                continue

            student = Student_Details(
                student_id=row["student_id"],
                student_name=row["student_name"],
                email=row["email"],  
            )
            db.add(student)
            inserted_count += 1
        
        db.commit()

        # Clear old marks and insert new ones
        db.query(Student_marks).delete()
        db.commit()

        
        marks_inserted = 0
        # Insert Student Marks + Pass/Fail logic
        for _, row in converted_marks_tb.iterrows():
            if (
                row["maths"] < 40 or
                row["science"] < 40 or
                row["english"] < 40 or
                row["social"] < 40
            ):
                result = "FAIL"
            else:
                result = "PASS"

            mark = Student_marks(
                student_id=row["student_id"],
                exam=row["exam"],
                maths=row["maths"],
                science=row["science"],
                english=row["english"],
                social=row["social"],
                result=result
            )
            db.add(mark)
            marks_inserted += 1

        db.commit()
        
        return {
            "message": "Excel uploaded successfully",
            "students_inserted": inserted_count,
            "marks_inserted": marks_inserted
        }
    
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


@router.get("/reports")
def get_reports(
    student_name: Optional[str] = Query(None, description="Enter student name"),
    exam: Optional[str] = Query(None, description="Enter exam name"),
    db: Session = Depends(get_db)
):
    """ Get filtered student reports """
    try:
        report_data = report_service.get_filtered_reports(db=db,
            requested_student_name=student_name,
            requested_exam=exam
        )
       
        if not report_data:
            return {"message": "No records found matching filters", "data": []}
        
        return {
            "total_records": len(report_data),
            "filters": {
                "student_name": student_name,
                "exam": exam
            },
            "data": report_data
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating report: {str(e)}")


@router.get("/Generate-report")
def generate_report(
    student_name: Optional[str] = Query(None, description="Filter by student name"),
    exam: Optional[str] = Query(None, description="Filter by exam name"),
    db: Session = Depends(get_db)
):
    """
    Export filtered report to Excel file
    - Includes student_id and student_name
    - Downloads as Excel format
    """
    try:
        # Get filtered data
        report_data = report_service.get_filtered_reports(
            db=db,
            requested_student_name=student_name,
            requested_exam=exam
        )
        
        if not report_data:
            raise HTTPException(status_code=404, detail="No records found matching filters")
        
        # Export to Excel
        file_path = "reports/student_report.xlsx"
        report_service.export_to_excel(report_data, file_path)
        
        return FileResponse(
            path=file_path,
            filename="student_report.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error exporting report: {str(e)}")


@router.post("/email-report")
def email_report(
    recipient_email: str = Query(..., description="Outlook email address to send report"),
    student_name: Optional[str] = Query(None, description="student name"),
    exam: Optional[str] = Query(None, description="exam name"),
    db: Session = Depends(get_db)
):
    """
    Generate filtered report and email as Excel attachment
    - Creates filtered report
    - Exports to Excel
    - Emails via Outlook to specified recipient
    - Logs email delivery status and failures
    """
    try:
        # Get filtered data
        report_data = report_service.get_filtered_reports(
            db=db,
            requested_student_name=student_name,
            requested_exam=exam,
        )

        if not report_data:
            raise HTTPException(status_code=404, detail="No records found matching filters")
        
        # Export to Excel
        file_path = "reports/student_report.xlsx"
        report_service.export_to_excel(report_data, file_path)
        
        # Prepare email
        filters_text = f"Student: {student_name or 'All'}, Exam: {exam or 'All'}"
        subject = f"Student Report - {filters_text}"
        body = f"""
Hello,

Please find attached the filtered student report with the following criteria:
- Student Name: {student_name or 'All'}
- Exam: {exam or 'All'}

Total Records: {len(report_data)}

Best regards,
Student Management System
        """
        # Send email
        if email_service is None:
            raise HTTPException(
                status_code=500,
                detail="Email service not configured. Set Azure AD environment variables and restart the application."
            )
        
        success = email_service.send_email_with_attachment(
            recipient_email=recipient_email,
            subject=subject,
            body=body,
            attachment_path=file_path,
            db=db
        )
        if not success:
            raise HTTPException(status_code=500, detail="Failed to send email. Check logs for details.")
        
        return {
            "message": "Report emailed successfully",
            "recipient": recipient_email,
            "records_sent": len(report_data),
            "filters": {
                "student_name": student_name,
                "exam": exam
            }
        }   
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error emailing report: {str(e)}")


@router.get("/email-logs")
def get_email_logs(
    status: Optional[str] = Query(None, description="Filter by status (SENT/FAILED/PENDING)"),
    db: Session = Depends(get_db)
):
    """
    Get email delivery logs
    - View all sent, failed, or pending emails
    - Track undeliverable emails with error messages
    """
    try:
        query = db.query(EmailLog)
        
        if status:
            query = query.filter(EmailLog.status == status.upper())
        
        logs = query.order_by(EmailLog.created_at.desc()).all()
        
        return {
            "total_records": len(logs),
            "status_filter": status,
            "logs": [
                {
                    "id": log.id,
                    "recipient_email": log.recipient_email,
                    "subject": log.subject,
                    "status": log.status,
                    "error_message": log.error_message,
                    "sent_at": log.sent_at,
                    "created_at": log.created_at
                }
                for log in logs
            ]
        }
   
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving logs: {str(e)}")


