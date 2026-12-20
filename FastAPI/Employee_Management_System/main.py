# ============================================================
# 🏢 Employee Management System - FastAPI + MySQL
# pip install fastapi uvicorn sqlalchemy pymysql
# Run: uvicorn main:app --reload
# ============================================================

from datetime import date, time, datetime
from decimal import Decimal
from enum import Enum
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import (
    create_engine, Column, Integer, String, Boolean, Date, Time, Text,
    Numeric, DateTime, ForeignKey, Enum as SAEnum, UniqueConstraint, func
)
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship

# ------------------------------------------------------------
# 🚀 App
# ------------------------------------------------------------
app = FastAPI(
    title="🏢 EMPLOYEE MANAGEMENT SYSTEM 🏢",
    description="✨ Manage **employees**, **departments**, **salaries** and **attendance** with FastAPI + MySQL ✨",
    version="1.0.0",
)

# ------------------------------------------------------------
# 🗄️ MySQL Configuration
# ------------------------------------------------------------
DATABASE_URL = "mysql+pymysql://root:Chitti%401234@localhost:3306/employee_db"
HIGH_SALARY = Decimal("50000")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class AttendanceStatus(str, Enum):
    present = "Present"
    absent = "Absent"
    leave = "Leave"


# ------------------------------------------------------------
# 🧱 Tables
# ------------------------------------------------------------
class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    employees = relationship("Employee", back_populates="department")


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False)
    phone = Column(String(15), nullable=True)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    designation = Column(String(50), nullable=True)
    salary = Column(Numeric(10, 2), nullable=False, default=0)
    joining_date = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True)  # soft delete
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    department = relationship("Department", back_populates="employees")
    attendance = relationship("Attendance", back_populates="employee", cascade="all, delete-orphan")


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (UniqueConstraint("employee_id", "date", name="uq_employee_date"),)

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, default=date.today, nullable=False)
    status = Column(SAEnum("Present", "Absent", "Leave", name="attendance_status"), default="Present")
    check_in = Column(Time, nullable=True)
    check_out = Column(Time, nullable=True)
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    employee = relationship("Employee", back_populates="attendance")


Base.metadata.create_all(bind=engine)


# ------------------------------------------------------------
# 🧾 Schemas (Pydantic)
# ------------------------------------------------------------
class DepartmentIn(BaseModel):
    name: str
    description: Optional[str] = None


class DepartmentOut(DepartmentIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class EmployeeIn(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    department_id: Optional[int] = None
    designation: Optional[str] = None
    salary: Decimal
    joining_date: Optional[date] = None
    is_active: bool = True


class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    department_id: Optional[int] = None
    designation: Optional[str] = None
    salary: Optional[Decimal] = None
    joining_date: Optional[date] = None
    is_active: Optional[bool] = None


class EmployeeOut(EmployeeIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class AttendanceIn(BaseModel):
    date: Optional[date] = None  # defaults to today
    status: AttendanceStatus = AttendanceStatus.present
    check_in: Optional[time] = None
    check_out: Optional[time] = None
    remarks: Optional[str] = None


class AttendanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    date: date
    status: AttendanceStatus
    check_in: Optional[time] = None
    check_out: Optional[time] = None
    remarks: Optional[str] = None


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
# 🏠 Home
# ------------------------------------------------------------
@app.get("/")
def home():
    return {"message": "🏢 ✨ EMPLOYEE MANAGEMENT SYSTEM ✨ 🚀"}


# ------------------------------------------------------------
# 🏬 DEPARTMENTS (helper, so you can create departments to test with)
# ------------------------------------------------------------
@app.post("/departments", response_model=DepartmentOut)
def add_department(data: DepartmentIn, db: Session = Depends(get_db)):
    dept = Department(**data.model_dump())
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return dept


# ------------------------------------------------------------
# ✅ EMPLOYEES
# ------------------------------------------------------------
@app.post("/employees", response_model=EmployeeOut)
def add_employee(data: EmployeeIn, db: Session = Depends(get_db)):
    if db.query(Employee).filter(Employee.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email already exists")
    emp = Employee(**data.model_dump())
    db.add(emp)
    db.commit()
    db.refresh(emp)
    return emp


@app.get("/employees", response_model=List[EmployeeOut])
def get_all_employees(db: Session = Depends(get_db)):
    return db.query(Employee).filter(Employee.is_active == True).all()


@app.get("/employees/{employee_id}", response_model=EmployeeOut)
def get_employee(employee_id: int, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == employee_id, Employee.is_active == True).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    return emp


@app.put("/employees/{employee_id}", response_model=EmployeeOut)
def update_employee(employee_id: int, data: EmployeeUpdate, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(emp, field, value)
    db.commit()
    db.refresh(emp)
    return emp


@app.delete("/employees/{employee_id}")
def delete_employee(employee_id: int, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    emp.is_active = False  # soft delete
    db.commit()
    return {"message": "Employee deleted"}


@app.get("/employees/department/{name}", response_model=List[EmployeeOut])
def get_by_department(name: str, db: Session = Depends(get_db)):
    return (
        db.query(Employee)
        .join(Department)
        .filter(Department.name.ilike(name), Employee.is_active == True)
        .all()
    )


@app.get("/high-salary-employees", response_model=List[EmployeeOut])
def high_salary_employees(db: Session = Depends(get_db)):
    return db.query(Employee).filter(Employee.salary >= HIGH_SALARY, Employee.is_active == True).all()


@app.get("/search-employee/{name}", response_model=List[EmployeeOut])
def search_employee(name: str, db: Session = Depends(get_db)):
    return db.query(Employee).filter(Employee.name.ilike(f"%{name}%"), Employee.is_active == True).all()


# ------------------------------------------------------------
# 🗓️ ATTENDANCE
# ------------------------------------------------------------
@app.post("/attendance/{employee_id}", response_model=AttendanceOut)
def mark_attendance(employee_id: int, data: AttendanceIn, db: Session = Depends(get_db)):
    if not db.query(Employee).filter(Employee.id == employee_id, Employee.is_active == True).first():
        raise HTTPException(status_code=404, detail="Employee not found")

    day = data.date or date.today()
    if db.query(Attendance).filter(Attendance.employee_id == employee_id, Attendance.date == day).first():
        raise HTTPException(status_code=400, detail="Attendance already marked for this date")

    record = Attendance(
        employee_id=employee_id,
        date=day,
        status=data.status.value,
        check_in=data.check_in,
        check_out=data.check_out,
        remarks=data.remarks,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@app.get("/attendance", response_model=List[AttendanceOut])
def get_attendance(
    employee_id: Optional[int] = None,
    on_date: Optional[date] = Query(None, alias="date"),
    db: Session = Depends(get_db),
):
    query = db.query(Attendance)
    if employee_id is not None:
        query = query.filter(Attendance.employee_id == employee_id)
    if on_date is not None:
        query = query.filter(Attendance.date == on_date)
    return query.order_by(Attendance.date.desc()).all()
