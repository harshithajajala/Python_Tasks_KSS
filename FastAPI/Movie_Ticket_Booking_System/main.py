from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Annotated

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StringConstraints

DB_PATH = Path(__file__).with_name("movie_booking.db")
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@asynccontextmanager
async def lifespan(app: FastAPI):
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS movies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                genre TEXT NOT NULL,
                language TEXT NOT NULL,
                duration_minutes INTEGER NOT NULL,
                show_time TEXT NOT NULL,
                total_seats INTEGER NOT NULL,
                available_seats INTEGER NOT NULL,
                ticket_price REAL NOT NULL,
                is_deleted INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id INTEGER NOT NULL,
                customer_name TEXT NOT NULL,
                email TEXT NOT NULL,
                seats INTEGER NOT NULL,
                total_amount REAL NOT NULL,
                booking_time TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'BOOKED',
                FOREIGN KEY (movie_id) REFERENCES movies(id)
            )
        """)
    yield


app = FastAPI(title="Movie Ticket Booking System", lifespan=lifespan)


class MovieCreate(BaseModel):
    title: Text
    genre: Text
    language: Text
    duration_minutes: int = Field(gt=0, le=600)
    show_time: Text
    total_seats: int = Field(gt=0, le=10000)
    ticket_price: float = Field(gt=0)


class MovieUpdate(MovieCreate):
    pass


class TicketRequest(BaseModel):
    customer_name: Text
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    seats: int = Field(gt=0, le=20)


def get_active_movie(movie_id: int):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM movies WHERE id = ? AND is_deleted = 0",
            (movie_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    return dict(row)


@app.get("/")
def home():
    return {"message": "Movie Ticket Booking System API is running"}


@app.post("/movies", status_code=201)
def add_movie(data: MovieCreate):
    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO movies
            (title, genre, language, duration_minutes, show_time,
             total_seats, available_seats, ticket_price, is_deleted)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
        """, (data.title, data.genre, data.language, data.duration_minutes,
              data.show_time, data.total_seats, data.total_seats, data.ticket_price))
        movie_id = cursor.lastrowid
    return get_active_movie(movie_id)


@app.get("/movies")
def get_movies():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM movies WHERE is_deleted = 0 ORDER BY id"
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/movies/{movie_id}")
def get_movie(movie_id: int):
    return get_active_movie(movie_id)


@app.put("/movies/{movie_id}")
def update_movie(movie_id: int, data: MovieUpdate):
    get_active_movie(movie_id)
    with get_db() as conn:
        booked = conn.execute("""
            SELECT COALESCE(SUM(seats), 0) AS count
            FROM bookings WHERE movie_id = ? AND status = 'BOOKED'
        """, (movie_id,)).fetchone()["count"]
        if data.total_seats < booked:
            raise HTTPException(409, detail=f"At least {booked} seats are already booked")
        available = data.total_seats - booked
        conn.execute("""
            UPDATE movies SET title=?, genre=?, language=?, duration_minutes=?,
            show_time=?, total_seats=?, available_seats=?, ticket_price=?
            WHERE id=? AND is_deleted=0
        """, (data.title, data.genre, data.language, data.duration_minutes,
              data.show_time, data.total_seats, available, data.ticket_price, movie_id))
    return get_active_movie(movie_id)


@app.delete("/movies/{movie_id}")
def delete_movie(movie_id: int):
    get_active_movie(movie_id)
    with get_db() as conn:
        conn.execute("UPDATE movies SET is_deleted=1 WHERE id=?", (movie_id,))
    return {"message": "Movie soft-deleted successfully", "movie_id": movie_id,
            "is_deleted": True}


@app.post("/book-ticket/{movie_id}", status_code=201)
def book_ticket(movie_id: int, data: TicketRequest):
    conn = get_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        movie = conn.execute(
            "SELECT * FROM movies WHERE id=? AND is_deleted=0", (movie_id,)
        ).fetchone()
        if movie is None:
            raise HTTPException(404, detail="Movie not found")
        if movie["available_seats"] < data.seats:
            raise HTTPException(409, detail=f"Only {movie['available_seats']} seats available")

        amount = movie["ticket_price"] * data.seats
        now = datetime.now(timezone.utc).isoformat()
        cursor = conn.execute("""
            INSERT INTO bookings
            (movie_id, customer_name, email, seats, total_amount, booking_time, status)
            VALUES (?, ?, ?, ?, ?, ?, 'BOOKED')
        """, (movie_id, data.customer_name, data.email.lower(), data.seats, amount, now))
        booking_id = cursor.lastrowid
        conn.execute("UPDATE movies SET available_seats=available_seats-? WHERE id=?",
                     (data.seats, movie_id))
        row = conn.execute("""
            SELECT b.*, m.title AS movie_title, m.show_time
            FROM bookings b JOIN movies m ON b.movie_id=m.id WHERE b.id=?
        """, (booking_id,)).fetchone()
        conn.commit()
        return dict(row)
    except HTTPException:
        conn.rollback()
        raise
    except sqlite3.Error:
        conn.rollback()
        raise HTTPException(500, detail="Database error while booking ticket")
    finally:
        conn.close()


@app.post("/cancel-ticket/{booking_id}")
def cancel_ticket(booking_id: int):
    conn = get_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        booking = conn.execute(
            "SELECT * FROM bookings WHERE id=?", (booking_id,)
        ).fetchone()
        if booking is None:
            raise HTTPException(404, detail="Booking not found")
        if booking["status"] == "CANCELLED":
            raise HTTPException(409, detail="Booking is already cancelled")
        conn.execute("UPDATE bookings SET status='CANCELLED' WHERE id=?", (booking_id,))
        conn.execute("UPDATE movies SET available_seats=available_seats+? WHERE id=?",
                     (booking["seats"], booking["movie_id"]))
        conn.commit()
        return {"message": "Ticket cancelled successfully", "booking_id": booking_id,
                "status": "CANCELLED", "seats_released": booking["seats"]}
    except HTTPException:
        conn.rollback()
        raise
    except sqlite3.Error:
        conn.rollback()
        raise HTTPException(500, detail="Database error while cancelling ticket")
    finally:
        conn.close()


@app.get("/available-shows")
def available_shows():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT id AS movie_id, title, genre, language, show_time,
                   ticket_price, total_seats, available_seats
            FROM movies WHERE is_deleted=0 AND available_seats>0
            ORDER BY show_time, id
        """).fetchall()
    return [dict(row) for row in rows]


@app.get("/bookings")
def get_bookings():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT b.id AS booking_id, b.movie_id, m.title AS movie_title,
                   b.customer_name, b.email, b.seats, b.total_amount,
                   b.booking_time, b.status
            FROM bookings b LEFT JOIN movies m ON b.movie_id=m.id
            ORDER BY b.id
        """).fetchall()
    return [dict(row) for row in rows]


@app.get("/search-movie/{name}")
def search_movie(name: str):
    name = name.strip()
    if not name:
        raise HTTPException(422, detail="Movie name cannot be empty")
    with get_db() as conn:
        rows = conn.execute("""
            SELECT * FROM movies WHERE is_deleted=0 AND title LIKE ? ORDER BY id
        """, (f"%{name}%",)).fetchall()
    return [dict(row) for row in rows]
