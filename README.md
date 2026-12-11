SeatDesk – Bus Booking and Seat Inventory System

1. Project Overview

SeatDesk is a bus booking and seat-inventory application built using Python, FastAPI, SQLAlchemy, SQLite, HTML, CSS, and JavaScript.

The project includes database management, trip search, passenger booking, payment processing, cancellation and refund handling, operator management, and additional search features.

2. Technologies Used

- Python 3.11+
- FastAPI
- SQLAlchemy
- SQLite
- bcrypt
- JWT Authentication
- HTML, CSS, JavaScript

3. Database Tables

The database contains five tables:

1. users
2. routes
3. trips
4. bookings
5. ledger

4. Seed Data

The database was populated using "seed_data.py".

Table| Records
Users| 20
Routes| 10
Trips| 50
Bookings| 110
Ledger entries| 102

The seed loader uses bcrypt password hashing.

5. SQL Reports

SQL queries are stored in "sql/reports.sql".

R1 – Route-wise Booking Summary

Origin| Destination| Bookings| Seats| Amount (INR)
Bengaluru| Chennai| 6| 24| 16440
Chennai| Bengaluru| 9| 21| 12230
Bengaluru| Hyderabad| 11| 27| 33070
Hyderabad| Bengaluru| 7| 21| 27900
Pune| Mumbai| 8| 21| 6620
Mumbai| Pune| 10| 29| 9730
Mumbai| Goa| 7| 17| 15450
Goa| Mumbai| 16| 38| 37440
Pune| Goa| 8| 24| 22100
Hyderabad| Pune| 10| 18| 14220

R2 – Bus Type Revenue

Bus Type| Amount (INR)
AC Seater| 67750
AC Sleeper| 70000

Non-AC Seater is excluded because its total is not greater than 60000.

R3 – Trips Without Bookings

Trip IDs: 13, 17, 20, 50.

"COUNT(b.id)" is used with a LEFT JOIN to correctly return zero for trips without bookings.

R4 – Old Held Bookings

Booking IDs: 8, 11, 14, 25, 28, 58, 63, 78, 104, 105, 106, 107.

Total rows: 12.

R5 – Ledger Summary

Entry Type| Entries| Amount (INR)
charge| 90| 195670
refund| 12| 12965

6. Backend Features

- User registration and login
- Password hashing and JWT authentication
- Current-user profile endpoint
- Trip listing, filtering, and pagination
- Trip details
- Booking creation
- Demo payment processing
- Booking cancellation and refund handling
- Operator dashboard
- Operator booking management and status updates
- Request processing-time middleware
- Application logging

7. Additional Features

- Route timetable generation
- Sorted route information using merge sort
- Trip search using cosine similarity
- AI-assisted trip query extraction
- Travel advisory search

8. Frontend

The frontend is built using HTML, CSS, and JavaScript and communicates with the FastAPI backend.

9. Project Structure

The project includes database modules, models, seed data, SQL reports, backend API files, frontend files, and supporting modules.

10. Running the Project

Activate the virtual environment:

.\venv\Scripts\Activate.ps1

Install dependencies:

pip install -r requirements.txt

Start the backend:

python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000

API documentation:

http://127.0.0.1:8000/docs

Frontend:

Open "web/index.html" using VS Code Live Server.

11. Running SQL Reports

From the project root:

python run_reports.py

12. Project Status

The database, SQL reports, backend APIs, frontend integration, booking workflow, cancellation/refund handling, and additional search features have been implemented and tested.