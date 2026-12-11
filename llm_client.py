import os

from mock_llm import mock_parse_trip_request
from schemas import TripQuery


def extract_trip_query(text: str) -> TripQuery:
    mode = os.getenv("LLM_MODE", "mock").lower()

    if mode == "mock":
        response = mock_parse_trip_request(text)

        if not response:
            raise ValueError("Could not understand the trip query")

        return TripQuery.model_validate_json(response)

    raise ValueError("Unsupported LLM_MODE: " + mode)
