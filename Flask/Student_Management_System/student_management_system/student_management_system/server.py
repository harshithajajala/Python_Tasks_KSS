# Student Management System - FastAPI + MySQL (backend)
# pip install -r requirements.txt
# First create the database in MySQL:  CREATE DATABASE student_db;

from urllib.parse import quote_plus

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker, Session

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- MySQL configuration ----------
DB_PASSWORD = "YOUR_PASSWORD"  # <-- put your MySQL password here
DATABASE_URL = f"mysql+pymysql://root:{quote_plus(Chitti%401234)}@localhost:3306/student_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


# ---------- Table model ----------
class StudentDB(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    age = Column(Integer, nullable=False)
    course = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False)


Base.metadata.create_all(bind=engine)


# ---------- Schema ----------
class Student(BaseModel):
    id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=100)
    age: int = Field(gt=0, lt=120)
    course: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=255)

    model_config = ConfigDict(from_attributes=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def find_student(student_id: int, db: Session):
    student = db.query(StudentDB).filter(StudentDB.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


# ---------- Routes ----------
@app.get("/")
def home():
    return {"message": "FastAPI + MySQL Student Management System"}


@app.post("/students")
def create_student(student: Student, db: Session = Depends(get_db)):
    if db.query(StudentDB).filter(StudentDB.id == student.id).first():
        raise HTTPException(status_code=400, detail="ID already exists")
    new_student = StudentDB(**student.model_dump())
    db.add(new_student)
    db.commit()
    db.refresh(new_student)
    return {"message": "Created", "data": Student.model_validate(new_student)}


@app.get("/students")
def get_all(db: Session = Depends(get_db)):
    students = db.query(StudentDB).order_by(StudentDB.id).all()
    return {"count": len(students), "data": [Student.model_validate(s) for s in students]}


@app.get("/students/{student_id}")
def get_one(student_id: int, db: Session = Depends(get_db)):
    return Student.model_validate(find_student(student_id, db))


@app.put("/students/{student_id}")
def update_student(student_id: int, updated: Student, db: Session = Depends(get_db)):
    student = find_student(student_id, db)
    student.name = updated.name
    student.age = updated.age
    student.course = updated.course
    student.email = updated.email
    db.commit()
    db.refresh(student)
    return {"message": "Updated", "data": Student.model_validate(student)}


@app.delete("/students/{student_id}")
def delete_student(student_id: int, db: Session = Depends(get_db)):
    db.delete(find_student(student_id, db))
    db.commit()
    return {"message": "Deleted"}
