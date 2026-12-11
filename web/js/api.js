const API_BASE_URL = "http://127.0.0.1:8000";

async function apiRequest(endpoint, options = {}) {
    const token = localStorage.getItem("seatdesk_token");

    const headers = {
        "Content-Type": "application/json",
        ...options.headers
    };

    if (token) {
        headers.Authorization = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(
            data.detail || "Something went wrong"
        );
    }

    return data;
}

const API = {

    register(fullName, email, password) {
        return apiRequest("/auth/register", {
            method: "POST",
            body: JSON.stringify({
                full_name: fullName,
                email: email,
                password: password
            })
        });
    },

    login(email, password) {
        return apiRequest("/auth/login", {
            method: "POST",
            body: JSON.stringify({
                email,
                password
            })
        });
    },

    // Get Current User Profile
    getMyProfile() {
        return apiRequest("/auth/me");
    },

    searchTrips(params) {
        const query = new URLSearchParams(params);
        return apiRequest(`/trips?${query.toString()}`);
    },

    getMyBookings() {
        return apiRequest("/bookings/my");
    },

    createBooking(tripId, seats = 1) {
        return apiRequest("/bookings", {
            method: "POST",
            body: JSON.stringify({
                trip_id: tripId,
                seats: seats
            })
        });
    },

    payForBooking(bookingId) {
        return apiRequest(`/bookings/${bookingId}/pay`, {
            method: "POST"
        });
    },

    cancelBooking(bookingId) {
        return apiRequest(`/bookings/${bookingId}/cancel`, {
            method: "POST"
        });
    }
};