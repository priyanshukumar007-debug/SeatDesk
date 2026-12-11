import bcrypt

from db import Base, engine, SessionLocal
from models import User, Route, Trip, Booking, Ledger
from seed_data import build


def load_seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        if db.query(User).first():
            print("Seed data already exists!")
            return

        data = build()

        password_hash = bcrypt.hashpw(
            data["demo_password"].encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        # Insert users
        db.add_all([
            User(
                **user,
                password_hash=password_hash
            )
            for user in data["users"]
        ])
        db.flush()

        # Insert routes
        db.add_all([
            Route(**route)
            for route in data["routes"]
        ])
        db.flush()

        # Insert trips
        db.add_all([
            Trip(**trip)
            for trip in data["trips"]
        ])
        db.flush()

        # Insert bookings
        db.add_all([
            Booking(**booking)
            for booking in data["bookings"]
        ])
        db.flush()

        # Insert ledger
        db.add_all([
            Ledger(**entry)
            for entry in data["ledger"]
        ])

        db.commit()

        print("Seed data loaded successfully!")

    except Exception as error:
        db.rollback()
        print("Error:", error)

    finally:
        db.close()


if __name__ == "__main__":
    load_seed()