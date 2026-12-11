import time
import logging
from datetime import datetime

import re

from algo import cosine_similarity
from advisories import ADVISORIES

from algo import merge_sorted
from llm_client import extract_trip_query

from fastapi import (
    FastAPI,
    Request,
    Depends,
    HTTPException,
    status,
    Query
)
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func

from db import get_db
from models import User, Trip, Route, Booking, Ledger

from schemas import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
    TripResponse,
    TripPageResponse,
    BookingCreate,
    BookingResponse,
    CancellationResponse,
    BookingStatusUpdate,
    AITripSearchRequest
)

from security import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)

from seed_data import DESK_NOW


# Logging configuration
logging.basicConfig(
    filename="notifications.log",
    level=logging.INFO,
    format="%(asctime)s - %(message)s"
)


# FastAPI application
app = FastAPI(
    title="SeatDesk API",
    description="Secured Seat Booking API",
    version="1.0.0"
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request timing middleware
@app.middleware("http")
async def process_time_middleware(request: Request, call_next):
    start_time = time.perf_counter()

    response = await call_next(request)

    process_time = time.perf_counter() - start_time

    response.headers["X-Process-Time"] = str(process_time)

    logging.info(
        "%s %s %s %.6f seconds",
        request.method,
        request.url.path,
        response.status_code,
        process_time
    )

    return response


# Health endpoint
@app.get("/health")
def health_check():
    return {"status": "ok"}


# User Registration
@app.post(
    "/auth/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(
        User.email == data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    if len(data.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=422,
            detail="Password must not exceed 72 bytes"
        )

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        role="passenger"
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user)

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# User Login
@app.post(
    "/auth/login",
    response_model=TokenResponse
)
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.email == data.email
    ).first()

    if not user or not verify_password(
        data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Wrong email or password"
        )

    token = create_access_token(user)

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# Get Current User Profile
@app.get(
    "/auth/me",
    response_model=UserResponse
)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user


# Helper: Calculate available seats
def get_trip_seats_query(db: Session):
    booked_seats = (
        db.query(
            Booking.trip_id.label("trip_id"),
            func.coalesce(func.sum(Booking.seats), 0).label("booked")
        )
        .filter(Booking.status != "cancelled")
        .group_by(Booking.trip_id)
        .subquery()
    )

    return (
        db.query(
            Trip,
            Route,
            (
                Trip.total_seats -
                func.coalesce(booked_seats.c.booked, 0)
            ).label("seats_left")
        )
        .join(Route, Trip.route_id == Route.id)
        .outerjoin(
            booked_seats,
            Trip.id == booked_seats.c.trip_id
        )
    )


# Helper: Format trip response
def format_trip(trip, route, seats_left):
    return {
        "id": trip.id,
        "origin": route.origin,
        "destination": route.destination,
        "operator": trip.operator,
        "departure_at": str(trip.departure_at),
        "bus_type": trip.bus_type,
        "fare_inr": trip.fare_inr,
        "seats_left": max(0, int(seats_left))
    }


# List, Search, Filter and Paginate Trips
@app.get(
    "/trips",
    response_model=TripPageResponse
)
def list_trips(
    origin: str | None = None,
    destination: str | None = None,
    bus_type: str | None = None,
    max_fare: int | None = Query(default=None, ge=0),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    query = get_trip_seats_query(db).filter(
        Trip.departure_at >= DESK_NOW
    )

    if origin:
        query = query.filter(
            Route.origin.ilike(f"%{origin}%")
        )

    if destination:
        query = query.filter(
            Route.destination.ilike(f"%{destination}%")
        )

    if bus_type:
        query = query.filter(
            Trip.bus_type.ilike(f"%{bus_type}%")
        )

    if max_fare is not None:
        query = query.filter(
            Trip.fare_inr <= max_fare
        )

    total = query.count()

    results = (
        query
        .order_by(Trip.departure_at.asc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    items = [
        format_trip(trip, route, seats_left)
        for trip, route, seats_left in results
    ]

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit
    }


# Get Single Trip Details
@app.get(
    "/trips/{trip_id}",
    response_model=TripResponse
)
def get_trip_details(
    trip_id: int,
    db: Session = Depends(get_db)
):
    result = (
        get_trip_seats_query(db)
        .filter(Trip.id == trip_id)
        .first()
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Unknown trip"
        )

    trip, route, seats_left = result

    return format_trip(trip, route, seats_left)


# Create Booking
@app.post(
    "/bookings",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED
)
def create_booking(
    data: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "passenger":
        raise HTTPException(
            status_code=403,
            detail="Only passengers can create bookings"
        )

    result = (
        get_trip_seats_query(db)
        .filter(
            Trip.id == data.trip_id,
            Trip.departure_at >= DESK_NOW
        )
        .first()
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Trip not found or departure has passed"
        )

    trip, route, seats_left = result

    if data.seats > seats_left:
        raise HTTPException(
            status_code=400,
            detail=f"Only {max(0, int(seats_left))} seats available"
        )

    booking = Booking(
        trip_id=trip.id,
        passenger_id=current_user.id,
        seats=data.seats,
        amount_inr=trip.fare_inr * data.seats,
        status="held",
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    db.add(booking)
    db.commit()
    db.refresh(booking)

    logging.info(
        "Booking created: booking_id=%s passenger_id=%s trip_id=%s",
        booking.id,
        current_user.id,
        trip.id
    )

    return booking


# Get My Bookings
@app.get(
    "/bookings/my",
    response_model=list[BookingResponse]
)
def get_my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    bookings = (
        db.query(Booking)
        .filter(Booking.passenger_id == current_user.id)
        .order_by(Booking.id.desc())
        .all()
    )

    return bookings


# Demo Payment API
@app.post("/bookings/{booking_id}/pay")
def pay_for_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    booking = (
        db.query(Booking)
        .filter(
            Booking.id == booking_id,
            Booking.passenger_id == current_user.id
        )
        .with_for_update()
        .first()
    )

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    if booking.status != "held":
        raise HTTPException(
            status_code=400,
            detail="Booking is not eligible for payment"
        )

    try:
        booking.status = "confirmed"

        payment = Ledger(
            booking_id=booking.id,
            entry_type="charge",
            amount_inr=booking.amount_inr
        )

        db.add(payment)
        db.commit()
        db.refresh(booking)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Payment processing failed"
        )

    logging.info(
        "Demo payment successful: booking_id=%s amount=%s",
        booking.id,
        booking.amount_inr
    )

    return {
        "message": "Demo payment successful",
        "booking_id": booking.id,
        "amount_inr": booking.amount_inr,
        "status": booking.status
    }


# Booking Cancellation and Refund API
@app.post(
    "/bookings/{booking_id}/cancel",
    response_model=CancellationResponse
)
# Booking Cancellation and Refund API
@app.post(
    "/bookings/{booking_id}/cancel",
    response_model=CancellationResponse
)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    booking = (
        db.query(Booking)
        .filter(
            Booking.id == booking_id,
            Booking.passenger_id == current_user.id
        )
        .with_for_update()
        .first()
    )

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    if booking.status == "cancelled":
        raise HTTPException(
            status_code=400,
            detail="Booking is already cancelled"
        )

    if booking.status not in ["held", "confirmed"]:
        raise HTTPException(
            status_code=400,
            detail="Booking cannot be cancelled"
        )

    refund_amount = 0

    try:
        if booking.status == "confirmed":
            refund_amount = booking.amount_inr

            refund = Ledger(
                booking_id=booking.id,
                entry_type="refund",
                amount_inr=refund_amount
            )
            db.add(refund)

        booking.status = "cancelled"
        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Cancellation failed"
        )

    logging.info(
        "Booking cancelled: booking_id=%s refund=%s",
        booking.id,
        refund_amount
    )

    return {
        "id": booking.id,
        "status": booking.status,
        "refund_inr": refund_amount
    }
# Operator Dashboard API
@app.get("/operator/dashboard")
def operator_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    operator_mapping = {
        1: "Coastline Express",
        2: "Highway Kings"
    }

    if current_user.role != "operator":
        raise HTTPException(
            status_code=403,
            detail="Only operators can access this dashboard"
        )

    operator_name = operator_mapping.get(current_user.id)

    if operator_name is None:
        raise HTTPException(
            status_code=403,
            detail="Operator mapping not found"
        )

    trips = (
        db.query(Trip)
        .filter(Trip.operator == operator_name)
        .all()
    )

    dashboard_trips = []

    for trip in trips:
        route = db.query(Route).filter(
            Route.id == trip.route_id
        ).first()

        bookings = (
            db.query(Booking, User)
            .join(User, Booking.passenger_id == User.id)
            .filter(Booking.trip_id == trip.id)
            .all()
        )

        booking_list = []

        for booking, passenger in bookings:
            booking_list.append({
                "booking_id": booking.id,
                "passenger_name": passenger.full_name,
                "seats": booking.seats,
                "amount_inr": booking.amount_inr,
                "status": booking.status
            })

        dashboard_trips.append({
            "trip_id": trip.id,
            "origin": route.origin,
            "destination": route.destination,
            "departure_at": trip.departure_at,
            "bus_type": trip.bus_type,
            "fare_inr": trip.fare_inr,
            "total_seats": trip.total_seats,
            "bookings": booking_list
        })

    return {
        "operator": operator_name,
        "total_trips": len(dashboard_trips),
        "trips": dashboard_trips
    }


# Operator Booking Management API
@app.get("/operator/bookings")
def get_operator_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    operator_mapping = {
        1: "Coastline Express",
        2: "Highway Kings"
    }

    if current_user.role != "operator":
        raise HTTPException(
            status_code=403,
            detail="Only operators can access bookings"
        )

    operator_name = operator_mapping.get(current_user.id)

    if operator_name is None:
        raise HTTPException(
            status_code=403,
            detail="Operator mapping not found"
        )

    results = (
        db.query(Booking, Trip, Route, User)
        .join(Trip, Booking.trip_id == Trip.id)
        .join(Route, Trip.route_id == Route.id)
        .join(User, Booking.passenger_id == User.id)
        .filter(Trip.operator == operator_name)
        .order_by(Booking.id.desc())
        .all()
    )

    booking_list = []

    for booking, trip, route, passenger in results:
        booking_list.append({
            "booking_id": booking.id,
            "trip_id": trip.id,
            "passenger_name": passenger.full_name,
            "origin": route.origin,
            "destination": route.destination,
            "seats": booking.seats,
            "amount_inr": booking.amount_inr,
            "status": booking.status
        })

    return {
        "operator": operator_name,
        "total_bookings": len(booking_list),
        "bookings": booking_list
    }


# Operator Update Booking Status API
@app.patch("/operator/bookings/{booking_id}/status")
def update_operator_booking_status(
    booking_id: int,
    data: BookingStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    operator_mapping = {
        1: "Coastline Express",
        2: "Highway Kings"
    }

    if current_user.role != "operator":
        raise HTTPException(
            status_code=403,
            detail="Only operators can update bookings"
        )

    operator_name = operator_mapping.get(current_user.id)

    if operator_name is None:
        raise HTTPException(
            status_code=403,
            detail="Operator mapping not found"
        )

    booking = (
        db.query(Booking)
        .join(Trip, Booking.trip_id == Trip.id)
        .filter(
            Booking.id == booking_id,
            Trip.operator == operator_name
        )
        .first()
    )

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found for this operator"
        )

    allowed_transitions = {
        "confirmed": ["boarded"],
        "boarded": ["completed"]
    }

    if data.status not in allowed_transitions.get(
        booking.status, []
    ):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot change booking from {booking.status} to {data.status}"
        )

    booking.status = data.status
    db.commit()
    db.refresh(booking)

    logging.info(
        "Operator booking status updated: booking_id=%s status=%s operator=%s",
        booking.id,
        booking.status,
        operator_name
    )

    return {
        "message": "Booking status updated successfully",
        "booking_id": booking.id,
        "status": booking.status
    }


# Combined Route Timetable
@app.get("/routes/{route_id}/timetable")
def get_route_timetable(
    route_id: int,
    operator_a: str = Query(...),
    operator_b: str = Query(...),
    db: Session = Depends(get_db)
):
    route = db.query(Route).filter(
        Route.id == route_id
    ).first()

    if route is None:
        raise HTTPException(
            status_code=404,
            detail="Route not found"
        )

    trips_a = db.query(Trip).filter(
        Trip.route_id == route_id,
        Trip.operator == operator_a,
        Trip.departure_at >= DESK_NOW
    ).order_by(Trip.departure_at).all()

    trips_b = db.query(Trip).filter(
        Trip.route_id == route_id,
        Trip.operator == operator_b,
        Trip.departure_at >= DESK_NOW
    ).order_by(Trip.departure_at).all()

    list_a = [
        {
            "trip_id": trip.id,
            "operator": trip.operator,
            "departure_at": trip.departure_at
        }
        for trip in trips_a
    ]

    list_b = [
        {
            "trip_id": trip.id,
            "operator": trip.operator,
            "departure_at": trip.departure_at
        }
        for trip in trips_b
    ]

    return merge_sorted(
        list_a,
        list_b,
        key=lambda trip: trip["departure_at"]
    )


# AI Trip Search
@app.post("/ai/search")
def ai_trip_search(
    request: AITripSearchRequest,
    db: Session = Depends(get_db)
):
    try:
        parsed = extract_trip_query(request.query)

    except Exception as exc:
        print("AI SEARCH ERROR:", repr(exc))
        raise HTTPException(
            status_code=502,
            detail="Could not understand the trip query"
        )

    query = get_trip_seats_query(db).filter(
        Trip.departure_at >= DESK_NOW
    )

    if parsed.origin:
        query = query.filter(
            func.lower(Route.origin) == parsed.origin.lower()
        )

    if parsed.destination:
        query = query.filter(
            func.lower(Route.destination) == parsed.destination.lower()
        )

    if parsed.bus_type:
        query = query.filter(
            func.lower(Trip.bus_type) == parsed.bus_type.lower()
        )

    if parsed.max_fare_inr is not None:
        query = query.filter(
            Trip.fare_inr <= parsed.max_fare_inr
        )

    total = query.count()

    rows = (
        query
        .order_by(Trip.id.asc())
        .limit(5)
        .all()
    )

    # IMPORTANT FIX:
    # Each row contains trip, route and seats_left.
    trips = [
        format_trip(trip, route, seats_left)
        for trip, route, seats_left in rows
    ]

    return {
        "parsed": parsed.model_dump(),
        "total": total,
        "trips": trips
    }

def tokenize_policy_text(text):
    return re.findall(r"\b[a-z0-9]+\b", text.lower())


def policy_vector(text, vocabulary):
    words = tokenize_policy_text(text)
    return [words.count(word) for word in vocabulary]


@app.get("/advisories/search")
def search_advisories(
    q: str = Query(..., min_length=3),
    top_k: int = Query(3, ge=1, le=8)
):
    query_words = tokenize_policy_text(q)

    documents = [
        advisory["title"] + " " + advisory["text"]
        for advisory in ADVISORIES
    ]

    vocabulary = sorted(
        set(query_words).union(
            word
            for document in documents
            for word in tokenize_policy_text(document)
        )
    )

    query_vector = policy_vector(q, vocabulary)

    results = []

    for advisory, document in zip(ADVISORIES, documents):
        document_vector = policy_vector(document, vocabulary)

        score = cosine_similarity(
            query_vector,
            document_vector
        )

        results.append({
            "id": advisory["id"],
            "title": advisory["title"],
            "score": round(score, 4)
        })

    results.sort(
        key=lambda item: (-item["score"], item["id"])
    )

    return results[:top_k]