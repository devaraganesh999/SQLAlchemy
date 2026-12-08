from sqlalchemy import Table, Column, Integer, ForeignKey
from app.database import Base

#Why we need a association table


student_course = Table(
    "student_course",Base.metadata,
    Column("student_id", Integer, ForeignKey("students.id"), primary_key=True),
    Column("course_id", Integer, ForeignKey("courses.id"), primary_key=True)
)