from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    CheckConstraint
)

from sqlalchemy.orm import relationship

from db import Base


# USER MODEL
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)

    email = Column(
        String(255),
        unique=True,
        nullable=False
    )

    password_hash = Column(String(255), nullable=False)

    full_name = Column(String(100), nullable=False)

    role = Column(
        String(20),
        nullable=False,
        default="passenger"
    )

    __table_args__ = (
        CheckConstraint(
            "role IN ('passenger', 'operator', 'conductor')"
        ),
    )


# ROUTE MODEL
class Route(Base):
    __tablename__ = "routes"

    id = Column(Integer, primary_key=True)

    origin = Column(String(50), nullable=False)

    destination = Column(String(50), nullable=False)

    distance_km = Column(Integer, nullable=False)

    trips = relationship(
        "Trip",
        back_populates="route"
    )


# TRIP MODEL
class Trip(Base):
    __tablename__ = "trips"

    id = Column(Integer, primary_key=True)

    route_id = Column(
        Integer,
        ForeignKey("routes.id"),
        nullable=False
    )

    operator = Column(String(50), nullable=False)

    departure_at = Column(String(19), nullable=False)

    bus_type = Column(String(20), nullable=False)

    fare_inr = Column(Integer, nullable=False)

    total_seats = Column(Integer, nullable=False)

    route = relationship(
        "Route",
        back_populates="trips"
    )

    bookings = relationship(
        "Booking",
        back_populates="trip"
    )


# BOOKING MODEL
class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True)

    trip_id = Column(
        Integer,
        ForeignKey("trips.id"),
        nullable=False
    )

    passenger_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    seats = Column(Integer, nullable=False)

    amount_inr = Column(Integer, nullable=False)

    status = Column(
        String(20),
        nullable=False,
        default="held"
    )

    created_at = Column(String(19), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('held', 'confirmed', 'boarded', 'completed', 'cancelled')"
        ),
    )

    trip = relationship(
        "Trip",
        back_populates="bookings"
    )


# LEDGER MODEL
class Ledger(Base):
    __tablename__ = "ledger"

    id = Column(Integer, primary_key=True)

    booking_id = Column(
        Integer,
        ForeignKey("bookings.id"),
        nullable=False
    )

    entry_type = Column(String(10), nullable=False)

    amount_inr = Column(Integer, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "entry_type IN ('charge', 'refund')"
        ),
    )