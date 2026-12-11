def merge_sorted(a, b, key=lambda x: x):
    result = []
    i = 0
    j = 0

    while i < len(a) and j < len(b):
        if key(a[i]) <= key(b[j]):
            result.append(a[i])
            i += 1
        else:
            result.append(b[j])
            j += 1

    result.extend(a[i:])
    result.extend(b[j:])

    return result


def second_highest_fare(fares):
    largest = None
    second = None

    for fare in fares:
        if largest is None or fare > largest:
            second = largest
            largest = fare
        elif fare != largest and (second is None or fare > second):
            second = fare

    return second


def duplicate_bookings(bookings):
    counts = {}

    for booking in bookings:
        pair = (
            booking["passenger_id"],
            booking["trip_id"]
        )
        counts[pair] = counts.get(pair, 0) + 1

    return sorted(
        pair for pair, count in counts.items()
        if count > 1
    )


def pairs_for_budget_nested(fares, budget):
    pairs = []
    comparisons = 0

    for i in range(len(fares)):
        for j in range(i + 1, len(fares)):
            comparisons += 1

            if fares[i] + fares[j] == budget:
                pairs.append((i, j))

    return pairs, comparisons


def pairs_for_budget_hashed(fares, budget):
    pairs = []
    earlier_indices = {}
    lookups = 0

    for j, fare in enumerate(fares):
        needed = budget - fare

        lookups += 1
        matching_indices = earlier_indices.get(needed, [])

        for i in matching_indices:
            pairs.append((i, j))

        earlier_indices.setdefault(fare, []).append(j)

    pairs.sort()

    return pairs, lookups

import math


def cosine_similarity(a, b):
    dot_product = sum(x * y for x, y in zip(a, b))

    magnitude_a = math.sqrt(sum(x * x for x in a))
    magnitude_b = math.sqrt(sum(y * y for y in b))

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)