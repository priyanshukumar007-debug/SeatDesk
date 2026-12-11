from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# User Registration
class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=8, max_length=72)
    full_name: str


# User Login
class LoginRequest(BaseModel):
    email: str
    password: str


# JWT Token Response
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# User Response
class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str


# Trip Response
class TripResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    origin: str
    destination: str
    operator: str
    departure_at: str
    bus_type: str
    fare_inr: int
    seats_left: int


# Paginated Trip Response
class TripPageResponse(BaseModel):
    items: list[TripResponse]
    total: int
    page: int
    limit: int


# Booking Request
class BookingCreate(BaseModel):
    trip_id: int
    seats: int = Field(ge=1, le=6)


# Booking Response
class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trip_id: int
    passenger_id: int
    seats: int
    amount_inr: int
    status: str
    created_at: str


# Booking Status Update
class BookingStatusUpdate(BaseModel):
    status: Literal["boarded", "completed"]


# Cancellation Response
class CancellationResponse(BaseModel):
    id: int
    status: str
    refund_inr: int


class TripQuery(BaseModel):
    origin: str | None = None
    destination: str | None = None
    max_fare_inr: int | None = None
    bus_type: str | None = None

class AITripSearchRequest(BaseModel):
    query: str = Field(min_length=1)  

class AITripSearchRequest(BaseModel):
    query: str = Field(min_length=1)    