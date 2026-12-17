# ============================================================
# 🎓 FastAPI Student Management System (CRUD) - MySQL Version
# pip install fastapi uvicorn sqlalchemy pymysql
# Run: uvicorn mysql_sms:app --reload
# ============================================================

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session

# ------------------------------------------------------------
# 🚀 App
# ------------------------------------------------------------
app = FastAPI()

# ------------------------------------------------------------
# 🗄️ MySQL Configuration
# (First create the database in MySQL:  CREATE DATABASE student_db;)
# ------------------------------------------------------------
DATABASE_URL = "mysql+pymysql://root:Chitti%401234@localhost:3306/student_db"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()

# ------------------------------------------------------------
# 🧱 Table Model
# ------------------------------------------------------------
class StudentDB(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    age = Column(Integer, nullable=False)
    course = Column(String(100), nullable=False)
    marks = Column(Float, nullable=False)

# Create table
Base.metadata.create_all(bind=engine)

# ------------------------------------------------------------
# 🧾 Schema (Pydantic)
# ------------------------------------------------------------
class Student(BaseModel):
    name: str
    age: int
    course: str
    marks: float

# ------------------------------------------------------------
# 🔌 DB Dependency
# ------------------------------------------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ------------------------------------------------------------
# Q1: Create FastAPI Application
# ------------------------------------------------------------
@app.get("/")
def home():
    return {"message": "Welcome to Student Management System"}

# ------------------------------------------------------------
# Q2: Add Student
# ------------------------------------------------------------
@app.post("/students")
def add_student(student: Student, db: Session = Depends(get_db)):
    new_student = StudentDB(
        name=student.name,
        age=student.age,
        course=student.course,
        marks=student.marks
    )

    db.add(new_student)
    db.commit()
    db.refresh(new_student)

    return {
    "message": "Student added successfully",
    "student": {
        "id": new_student.id,
        "name": new_student.name,
        "age": new_student.age,
        "course": new_student.course,
        "marks": new_student.marks
    }
}

# ------------------------------------------------------------
# Q3: Get All Students
# ------------------------------------------------------------
@app.get("/students")
def get_students(db: Session = Depends(get_db)):
    students = db.query(StudentDB).all()
    return students

# ------------------------------------------------------------
# Q4: Get Student By ID
# ------------------------------------------------------------
@app.get("/students/{id}")
def get_student(id: int, db: Session = Depends(get_db)):
    student = db.query(StudentDB).filter(StudentDB.id == id).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    return student

# ------------------------------------------------------------
# Q5: Update Student
# ------------------------------------------------------------
@app.put("/students/{id}")
def update_student(id: int, updated_student: Student, db: Session = Depends(get_db)):
    student = db.query(StudentDB).filter(StudentDB.id == id).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    student.name = updated_student.name
    student.age = updated_student.age
    student.course = updated_student.course
    student.marks = updated_student.marks

    db.commit()
    db.refresh(student)

    return {"message": "Student updated successfully", "student": student}

# ------------------------------------------------------------
# Q6: Delete Student
# ------------------------------------------------------------
@app.delete("/students/{id}")
def delete_student(id: int, db: Session = Depends(get_db)):
    student = db.query(StudentDB).filter(StudentDB.id == id).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    db.delete(student)
    db.commit()

    return {"message": "Student deleted successfully"}
