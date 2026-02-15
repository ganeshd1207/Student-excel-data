import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import and_
from database_model import Student_Details, Student_marks
from typing import List
import os


class ReportService:
    """Generate filtered reports from student marks data"""
    
    @staticmethod
    def get_filtered_reports(
        db: Session,
        requested_student_name: str | None, 
        requested_exam: str | None
    ) -> List[dict]:  #This function returns a list of dictionaries

        # Base query joining student details with marks
        query = db.query(
            Student_Details.student_id,
            Student_Details.student_name,
            Student_marks.exam,
            Student_marks.maths,
            Student_marks.science,
            Student_marks.english,
            Student_marks.social,
            Student_marks.result
        ).join(Student_marks, Student_Details.student_id == Student_marks.student_id)
        
        # Apply filters to extract only requested student name with all marks 
        filters = []
        if requested_student_name:
            condition =(Student_Details.student_name.ilike(f"%{requested_student_name}%"))
            filters.append(condition)
        if requested_exam:
            condition = (Student_marks.exam.ilike(f"%{requested_exam}%"))
            filters.append(condition)

        if filters:
            query = query.filter(and_(*filters))
        
        results = query.all()

        print(results)

        # Convert to list of dicts
        report_data = []
        for row in results:
            report_data.append({
                "student_id": row.student_id,
                "student_name": row.student_name,
                "exam": row.exam,
                "maths": row.maths,
                "science": row.science,
                "english": row.english,
                "social": row.social,
                "result": row.result
            })
        print(report_data)

        return report_data
    
    @staticmethod
    def export_to_excel(report_data: List[dict], file_path: str = "reports/student_report.xlsx"):

        # Create reports directory if not exists {to insure folder exist}
        os.makedirs(os.path.dirname(file_path) if os.path.dirname(file_path) else ".", exist_ok=True)
        
        # Convert to DataFrame{JASON TO table format}
        df = pd.DataFrame(report_data)
        
        # Export to Excel
        df.to_excel(file_path, index=False, sheet_name="Student Report")
        
        return file_path


# Global instance
report_service = ReportService()
