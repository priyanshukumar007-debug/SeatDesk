from algo import (
    merge_sorted,
    second_highest_fare,
    duplicate_bookings,
    pairs_for_budget_nested,
    pairs_for_budget_hashed
)
from seed_data import build


# Test 1: Merge Sorted
assert merge_sorted([360, 540, 1320], [375, 540, 900]) == [
    360, 375, 540, 540, 900, 1320
]

assert merge_sorted([], [5]) == [5]

assert merge_sorted(
    [(1, "a"), (2, "a")],
    [(1, "b"), (2, "b")],
    key=lambda t: t[0]
) == [(1, "a"), (1, "b"), (2, "a"), (2, "b")]


# Test 2: Second Highest Fare
assert second_highest_fare([920, 700, 920, 690, 700]) == 700
assert second_highest_fare([500, 500]) is None
assert second_highest_fare([]) is None


# Test 3: Duplicate Bookings
sample = [
    {"passenger_id": 1, "trip_id": 2},
    {"passenger_id": 1, "trip_id": 2},
    {"passenger_id": 1, "trip_id": 2},
    {"passenger_id": 3, "trip_id": 2}
]

assert duplicate_bookings(sample) == [(1, 2)]


# Test 4: Seed Data Checkpoints
data = build()
fares = [t["fare_inr"] for t in data["trips"]]

assert second_highest_fare(fares) == 1500

assert duplicate_bookings(data["bookings"]) == [
    (6, 15), (15, 48), (18, 47), (20, 43)
]


# Test 5: Budget Pair Functions
expected_1000 = [(0, 25), (2, 24), (23, 42), (27, 42)]

expected_1500 = [
    (0, 34), (2, 33), (17, 29), (20, 30),
    (20, 43), (25, 40), (35, 45), (35, 47),
    (42, 44), (45, 46), (46, 47)
]

nested_1000 = pairs_for_budget_nested(fares, 1000)
hashed_1000 = pairs_for_budget_hashed(fares, 1000)

assert nested_1000 == (expected_1000, 1225)
assert hashed_1000 == (expected_1000, 50)

nested_1500 = pairs_for_budget_nested(fares, 1500)
hashed_1500 = pairs_for_budget_hashed(fares, 1500)

assert nested_1500 == (expected_1500, 1225)
assert hashed_1500 == (expected_1500, 50)

print("All C1 algorithm tests passed!")