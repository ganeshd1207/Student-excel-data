from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from datetime import datetime


Base = declarative_base()

class Student_Details(Base):
    """Student Personal Details Table"""
    __tablename__ = "student_personal_details"
    
    student_id = Column(Integer, primary_key=True)
    student_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True)


class Student_marks(Base):
    """Academic Details Table - stores marks based on Student ID only"""
    __tablename__ = "academic_details"

    student_id = Column(Integer, ForeignKey("student_personal_details.student_id"), primary_key=True)
    exam = Column(String, index=True)
    maths = Column(Integer, nullable=False)
    science = Column(Integer, nullable=False)
    english = Column(Integer, nullable=False)
    social = Column(Integer, nullable=False)
    result = Column(String)


class EmailLog(Base):
    """Track email delivery and failures"""
    __tablename__ = "email_log"

    id = Column(Integer, primary_key=True)
    recipient_email = Column(String, nullable=False, index=True)
    subject = Column(String, nullable=False)
    status = Column(String, default="PENDING", index=True)  # PENDING, SENT, FAILED
    error_message = Column(String, nullable=True)
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)