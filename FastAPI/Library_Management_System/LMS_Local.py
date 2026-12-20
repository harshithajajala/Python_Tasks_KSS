"""LIBRARY MANAGEMENT SYSTEM | FastAPI + MongoDB Atlas
Run: python -m uvicorn LMS_Integer:app --reload --port 8011
Swagger: http://127.0.0.1:8011/docs
Use a transaction-capable Atlas cluster. Keep real credentials out of Git.
"""
import math
import os
import re
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

import certifi
from fastapi import FastAPI, HTTPException
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from pymongo import MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError

MONGO_URL = os.getenv(
    "MONGO_URI",
    "mongodb+srv://harshithajajala_db_user:6hHccIhJnLNERv8Z@cluster0.iwzefqg.mongodb.net/?authSource=admin",
)
DB_NAME = "lms_integer_db"
FINE_PER_DAY = 5.0  # INR per started 24 hours after the due time


@asynccontextmanager
async def lifespan(app):
    if "YOUR_PASSWORD" in MONGO_URL:
        raise RuntimeError("Set MONGO_URI or replace YOUR_PASSWORD in your private local copy.")
    with MongoClient(MONGO_URL, tlsCAFile=certifi.where(), tz_aware=True,
                     serverSelectionTimeoutMS=20000) as client:
        client.admin.command("ping")
        db = client[DB_NAME]
        db.books.create_index("isbn", unique=True)
        db.books.create_index("book_code", unique=True, sparse=True)
        db.borrow_records.create_index("borrow_code", unique=True, sparse=True)
        db.members.create_index("membership_id", unique=True)
        for key in ("book_id", "member_id", "due_date"):
            db.borrow_records.create_index([("return_date", 1), (key, 1)])
        app.state.db = db
        yield


app = FastAPI(title="Library Management System", docs_url=None, lifespan=lifespan,
              description="Create a book and member first. Use book_code 1 and membership_id 101 to issue a book. "
                          "Return it using borrow_code 501. Use positive integers for all IDs. Dates are UTC.")


@app.get("/docs", include_in_schema=False)
def swagger():
    page = get_swagger_ui_html(openapi_url=app.openapi_url, title=app.title)
    css = """<style>
    .swagger-ui .info .title {font-size:clamp(36px,6vw,56px)!important;
        font-weight:900!important;color:#063962!important;line-height:1.15}
    .swagger-ui .info {border-left:6px solid #08786a;padding-left:18px}
    </style>"""
    return HTMLResponse(page.body.decode().replace("</head>", css + "</head>"))


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=250)]
ID = Annotated[int, Field(gt=0, le=2147483647)]
Code = Annotated[int, Field(strict=True, gt=0, le=2147483647)]


class Book(BaseModel):
    model_config = ConfigDict(extra="forbid")
    book_code: Code = Field(examples=[1])
    title: Text = Field(examples=["Python Basics"])
    author: Text = Field(examples=["Anita Rao"])
    isbn: Text = Field(examples=["9780000000002"])
    category: Text = Field(examples=["Programming"])
    publisher: Text = Field(examples=["Learning Press"])
    published_year: int = Field(ge=1, le=9999, examples=[2025])
    total_copies: int = Field(ge=1, le=1000000, examples=[3])
    shelf_number: Text = Field(examples=["A-12"])
    description: str = Field("", max_length=5000)


class Member(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Text = Field(examples=["Gagan"])
    email: Text = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", examples=["gagan@example.com"])
    phone: Text = Field(pattern=r"^\+?[0-9]{7,15}$", examples=["9000000000"])
    membership_id: Code = Field(examples=[101])
    address: Text = Field(examples=["Hyderabad"])
    membership_status: Literal["Active", "Inactive"] = "Active"


class Issue(BaseModel):
    model_config = ConfigDict(extra="forbid")
    borrow_code: Code = Field(examples=[501])
    member_id: Code = Field(examples=[101], description="Membership ID or MongoDB _id")
    days: int = Field(14, ge=1, le=90)


def now():
    return datetime.now(timezone.utc)


def output(row):
    return dict(row)


def transaction(action):
    with app.state.db.client.start_session() as session:
        return session.with_transaction(action)


def reference(collection, value):
    row = collection.find_one({"_id": value}, {"_id": 1})
    if not row:
        raise HTTPException(404, "Unknown reference")
    return row["_id"]


def lookup(collection, id, session=None):
    row = collection.find_one({"_id": id, "is_deleted": False}, session=session)
    if not row:
        raise HTTPException(404, "Record missing or soft deleted")
    return row


def listing(collection, **filters):
    return [output(row) for row in collection.find({"is_deleted": False, **filters}).sort("_id", 1)]


def save(data, id=None):
    db = app.state.db
    book = isinstance(data, Book)
    collection = db.books if book else db.members

    def write(session):
        fields = data.model_dump()
        if id:
            previous = lookup(collection, id, session)
            key = "book_code" if book else "membership_id"
            if previous.get(key) and previous[key] != fields[key]:
                raise HTTPException(409, "Keep the original code when updating")
        fields["updated_at"] = now()
        if book:
            borrowed = 0
            if id:
                old = previous
                borrowed = old["total_copies"] - old["available_copies"]
            if data.total_copies < borrowed:
                raise HTTPException(409, "Total copies cannot be below outstanding loans")
            fields["available_copies"] = data.total_copies - borrowed
        if id:
            row = collection.find_one_and_update(
                {"_id": id, "is_deleted": False}, {"$set": fields},
                return_document=ReturnDocument.AFTER, session=session)
            if not row:
                raise HTTPException(404, "Record missing or soft deleted")
            return output(row)
        fields["_id"] = fields["book_code" if book else "membership_id"]
        fields.update(created_at=fields["updated_at"], is_deleted=False, deleted_at=None)
        collection.insert_one(fields, session=session)
        return output(fields)

    try:
        return transaction(write)
    except DuplicateKeyError:
        key = "ISBN or book code" if book else "Membership ID"
        raise HTTPException(409, key + " already exists, including archived records") from None


def archive(collection, key, id):
    def write(session):
        row = lookup(collection, id, session)
        if app.state.db.borrow_records.find_one({key: row["_id"], "return_date": None}, session=session):
            raise HTTPException(409, "Return outstanding books first")
        stamp = now()
        collection.update_one({"_id": row["_id"]}, {"$set": {
            "is_deleted": True, "deleted_at": stamp, "updated_at": stamp}}, session=session)
        return {"_id": id, "is_deleted": True, "deleted_at": stamp}
    return transaction(write)


# BOOKS
@app.post("/books", tags=["Books"], status_code=201)
def add_book(data: Book):
    return save(data)


@app.get("/books", tags=["Books"])
def list_books():
    return listing(app.state.db.books)


@app.get("/books/{id}", tags=["Books"])
def get_book(id: ID):
    return output(lookup(app.state.db.books, id))


@app.put("/books/{id}", tags=["Books"])
def update_book(id: ID, data: Book):
    return save(data, id)


@app.delete("/books/{id}", tags=["Books"])
def soft_delete_book(id: ID):
    return archive(app.state.db.books, "book_id", id)


@app.get("/search-book/{title}", tags=["Books"])
def search_by_title(title: Text):
    return listing(app.state.db.books, title={"$regex": re.escape(title), "$options": "i"})


@app.get("/available-books", tags=["Books"])
def available_books():
    return listing(app.state.db.books, available_copies={"$gt": 0})


@app.get("/issued-books", tags=["Books"])
def issued_books():
    """Titles with at least one outstanding copy, including overdue copies."""
    return listing(app.state.db.books, **{"$expr": {"$lt": ["$available_copies", "$total_copies"]}})


# MEMBERS
@app.post("/members", tags=["Members"], status_code=201)
def add_member(data: Member):
    return save(data)


@app.get("/members", tags=["Members"])
def list_members():
    return listing(app.state.db.members)


@app.get("/members/{id}", tags=["Members"])
def get_member(id: ID):
    return output(lookup(app.state.db.members, id))


@app.put("/members/{id}", tags=["Members"])
def update_member(id: ID, data: Member):
    return save(data, id)


@app.delete("/members/{id}", tags=["Members"])
def soft_delete_member(id: ID):
    return archive(app.state.db.members, "member_id", id)


# ISSUE AND RETURN
@app.post("/issue-book/{id}", tags=["Loans"], status_code=201)
def issue_book(id: ID, data: Issue):
    """Enter 1 in the path and choose a unique borrow_code for each loan."""
    def write(session):
        db = app.state.db
        book = lookup(db.books, id, session)
        member = lookup(db.members, data.member_id, session)
        if member["membership_status"] != "Active":
            raise HTTPException(409, "Membership inactive")
        if book["available_copies"] < 1:
            raise HTTPException(409, "No available copies")
        stamp = now()
        # Write both parent documents so concurrent edits or deletes conflict.
        db.members.update_one({"_id": member["_id"]}, {"$set": {"updated_at": stamp}}, session=session)
        db.books.update_one({"_id": book["_id"]}, {"$inc": {"available_copies": -1},
                            "$set": {"updated_at": stamp}}, session=session)
        loan = dict(_id=data.borrow_code, borrow_code=data.borrow_code, book_id=book["_id"], member_id=member["_id"], issue_date=stamp,
                    due_date=stamp + timedelta(days=data.days), return_date=None,
                    status="Issued", fine_amount=0.0, created_at=stamp, updated_at=stamp)
        db.borrow_records.insert_one(loan, session=session)
        return output(loan)
    try:
        return transaction(write)
    except DuplicateKeyError:
        raise HTTPException(409, "Borrow code already used") from None


def overdue_days(due, stamp):
    return max(0, math.ceil((stamp - due).total_seconds() / 86400))


def fine(due, stamp):
    return FINE_PER_DAY * overdue_days(due, stamp)


@app.post("/return-book/{id}", tags=["Loans"])
def return_book(id: ID):
    """Use the borrow code or record _id, so multiple copies can be returned independently."""
    def write(session):
        db = app.state.db
        loan = db.borrow_records.find_one({"_id": id}, session=session)
        if not loan:
            raise HTTPException(404, "Borrow record missing")
        if loan["return_date"] is not None:
            raise HTTPException(409, "Already returned")
        stamp = now()
        fields = dict(status="Returned", return_date=stamp, updated_at=stamp,
                      fine_amount=fine(loan["due_date"], stamp))
        db.borrow_records.update_one({"_id": loan["_id"]}, {"$set": fields}, session=session)
        result = db.books.update_one({"_id": loan["book_id"], "is_deleted": False,
                                      "$expr": {"$lt": ["$available_copies", "$total_copies"]}},
                                     {"$inc": {"available_copies": 1}, "$set": {"updated_at": stamp}},
                                     session=session)
        if not result.matched_count:
            raise HTTPException(409, "Check book inventory")
        return output({**loan, **fields})
    return transaction(write)


# HISTORY — refresh late status and fines on read, freeze fines on return.
def history(filters, only_overdue=False, stamp=None):
    records = app.state.db.borrow_records
    stamp = stamp or now()
    late = {"return_date": None, "due_date": {"$lt": stamp}}
    for row in records.find({**filters, **late}):
        amount = fine(row["due_date"], stamp)
        records.update_one({"_id": row["_id"], "return_date": None, "fine_amount": {"$lt": amount}},
                           {"$set": {"status": "Overdue", "fine_amount": amount, "updated_at": stamp}})
    query = {**filters, **late} if only_overdue else filters
    return [output(row) for row in records.find(query).sort("issue_date", -1)]


@app.get("/borrow-records", tags=["History"])
def borrowing_history(book_id: ID | None = None, member_id: ID | None = None):
    filters = {}
    if book_id:
        filters["book_id"] = reference(app.state.db.books, book_id)
    if member_id:
        filters["member_id"] = reference(app.state.db.members, member_id)
    return history(filters)


@app.get("/borrow-records/{id}", tags=["History"])
def borrow_record(id: ID):
    rows = history({"_id": id})
    if not rows:
        raise HTTPException(404, "Borrow record missing")
    return rows[0]


@app.get("/overdue-books", tags=["History"])
def overdue_books():
    return history({}, only_overdue=True)


# FINES
class FineDetails(BaseModel):
    borrow_code: Code | None = None
    borrow_id: ID
    book_id: ID
    member_id: ID
    status: str
    due_date: datetime
    return_date: datetime | None
    overdue_days: int
    fine_per_day: float
    fine_amount: float
    currency: str


@app.get("/fine-amount/{borrow_id}", tags=["Fines"], response_model=FineDetails,
         summary="Get fine amount for one borrowing record")
def get_fine_amount(borrow_id: ID):
    """Enter borrow_code (501) or _id from POST /issue-book or GET /borrow-records.
    Each started 24 hours past the due time costs ₹5. The fine stops growing on return.
    This endpoint does not collect payment.
    """
    stamp = now()
    rows = history({"_id": borrow_id}, stamp=stamp)
    if not rows:
        raise HTTPException(404, "Borrow record missing")
    loan = rows[0]
    days = overdue_days(loan["due_date"], loan["return_date"] or stamp)
    return FineDetails(
        borrow_code=loan.get("borrow_code"), borrow_id=loan["_id"], book_id=loan["book_id"], member_id=loan["member_id"],
        status=loan["status"], due_date=loan["due_date"], return_date=loan["return_date"],
        overdue_days=days, fine_per_day=FINE_PER_DAY, fine_amount=loan["fine_amount"],
        currency="INR",
    )