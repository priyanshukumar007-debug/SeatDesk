const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");
const searchForm = document.getElementById("search-form");
const messageBox = document.getElementById("message");
const tripList = document.getElementById("trip-list");
const bookingList = document.getElementById("booking-list");
const logoutButton = document.getElementById("logout-button");

// Dashboard Elements
const profileName = document.getElementById("profile-name");
const profileEmail = document.getElementById("profile-email");
const profileRole = document.getElementById("profile-role");

const totalBookings = document.getElementById("total-bookings");
const confirmedBookings = document.getElementById("confirmed-bookings");
const cancelledBookings = document.getElementById("cancelled-bookings");

// Show Success and Error Messages
function showMessage(message, isError = false) {
    messageBox.textContent = message;

    messageBox.style.display = "block";
    messageBox.style.color = isError ? "#dc2626" : "#15803d";

    messageBox.style.background = isError
        ? "#fee2e2"
        : "#e8f5e9";

    messageBox.style.padding = "12px 15px";
    messageBox.style.borderRadius = "8px";
    messageBox.style.fontWeight = "bold";
    messageBox.style.textAlign = "center";

    messageBox.scrollIntoView({
        behavior: "smooth",
        block: "center"
    });
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

// Update Login and Logout buttons
function updateAuthUI() {
    const isLoggedIn = Boolean(
        localStorage.getItem("seatdesk_token")
    );

    logoutButton.hidden = !isLoggedIn;
}

// Reset Dashboard
function resetDashboard() {
    profileName.textContent = "Please login";
    profileEmail.textContent = "-";
    profileRole.textContent = "-";

    totalBookings.textContent = "0";
    confirmedBookings.textContent = "0";
    cancelledBookings.textContent = "0";
}

// Load User Dashboard
async function loadDashboard(bookings = null) {
    if (!localStorage.getItem("seatdesk_token")) {
        resetDashboard();
        return;
    }

    try {
        const [profile, bookingData] = await Promise.all([
            API.getMyProfile(),
            bookings === null
                ? API.getMyBookings()
                : Promise.resolve(bookings)
        ]);

        const myBookings = Array.isArray(bookingData)
            ? bookingData
            : (bookingData.items || []);

        profileName.textContent = profile.full_name || "User";
        profileEmail.textContent = profile.email || "-";
        profileRole.textContent = profile.role || "-";

        totalBookings.textContent = myBookings.length;

        confirmedBookings.textContent = myBookings.filter(
            booking =>
                String(booking.status).toLowerCase() === "confirmed"
        ).length;

        cancelledBookings.textContent = myBookings.filter(
            booking =>
                String(booking.status).toLowerCase() === "cancelled"
        ).length;

    } catch (error) {
        console.error("Dashboard Error:", error);
        showMessage(error.message, true);
    }
}

// Registration
async function handleRegistration(form) {
    const fullName = form.elements.full_name.value.trim();
    const email = form.elements.email.value.trim();
    const password = form.elements.password.value;

    if (!fullName || !email || !password) {
        showMessage("Please fill in all registration fields.", true);
        return;
    }

    if (password.length < 8) {
        showMessage("Password must be at least 8 characters.", true);
        return;
    }

    try {
        const result = await API.register(
            fullName,
            email,
            password
        );

        showMessage(
            result.message || "Account created successfully! Please login."
        );

        form.reset();

    } catch (error) {
        showMessage(error.message, true);
    }
}

// Login
async function handleLogin(form) {
    const email = form.elements.email.value.trim();
    const password = form.elements.password.value;

    if (!email || !password) {
        showMessage("Please enter email and password.", true);
        return;
    }

    try {
        const data = await API.login(email, password);

        if (!data.access_token) {
            throw new Error("Login token was not received.");
        }

        localStorage.setItem("seatdesk_token", data.access_token);

        updateAuthUI();

        showMessage("Login successful!");
        form.reset();

        await loadBookings();

    } catch (error) {
        showMessage(error.message, true);
    }
}

// Logout
function handleLogout() {
    localStorage.removeItem("seatdesk_token");

    updateAuthUI();

    bookingList.textContent = "Please login to view your bookings.";

    resetDashboard();

    showMessage("You have logged out successfully!");

    loginForm.reset();
}

// Search Trips
async function handleSearch(form) {
    const params = {};

    const origin = form.elements.origin.value.trim();
    const destination = form.elements.destination.value.trim();
    const maxFare = form.elements["max-fare"].value;

    if (origin) params.origin = origin;
    if (destination) params.destination = destination;

    if (maxFare) {
        const fare = Number(maxFare);

        if (!Number.isFinite(fare) || fare <= 0) {
            showMessage("Enter a valid maximum fare.", true);
            return;
        }

        params.max_fare = fare;
    }

    try {
        showMessage("Searching trips...");

        const data = await API.searchTrips(params);
        const trips = Array.isArray(data) ? data : (data.items || []);

        renderTrips(trips);
        showMessage(`${trips.length} trip(s) found.`);

    } catch (error) {
        showMessage(error.message, true);
    }
}

// Display Trips
function renderTrips(trips) {
    tripList.replaceChildren();

    if (!trips.length) {
        tripList.textContent = "No trips found.";
        return;
    }

    trips.forEach(trip => {
        const card = document.createElement("article");
        card.className = "trip-card";

        card.innerHTML = `
            <h3>${escapeHTML(trip.origin)} to ${escapeHTML(trip.destination)}</h3>
            <p><strong>Operator:</strong> ${escapeHTML(trip.operator)}</p>
            <p><strong>Departure:</strong> ${escapeHTML(trip.departure_at)}</p>
            <p><strong>Bus:</strong> ${escapeHTML(trip.bus_type)}</p>
            <p><strong>Fare:</strong> ₹${escapeHTML(trip.fare_inr)}</p>
            <p><strong>Seats left:</strong> ${escapeHTML(trip.seats_left)}</p>

            <form data-action="book" data-trip-id="${escapeHTML(trip.id)}">
                <button type="submit">Book One Seat</button>
            </form>
        `;

        tripList.appendChild(card);
    });
}

// Create Booking
async function handleBooking(form) {
    if (!localStorage.getItem("seatdesk_token")) {
        showMessage("Please login before booking.", true);
        return;
    }

    const tripId = Number(form.dataset.tripId);

    if (!Number.isInteger(tripId) || tripId <= 0) {
        showMessage("Invalid trip selected.", true);
        return;
    }

    try {
        await API.createBooking(tripId, 1);

        showMessage("Booking created successfully! Please complete payment.");
        await loadBookings();

    } catch (error) {
        showMessage(error.message, true);
    }
}

// Pay for Booking
async function handlePayment(button) {
    if (!localStorage.getItem("seatdesk_token")) {
        showMessage("Please login before payment.", true);
        return;
    }

    const bookingId = Number(button.dataset.bookingId);

    if (!Number.isInteger(bookingId) || bookingId <= 0) {
        showMessage("Invalid booking selected.", true);
        return;
    }

    try {
        button.disabled = true;
        button.textContent = "Processing...";

        const result = await API.payForBooking(bookingId);

        // Show success message immediately after payment
        showMessage(
            result?.message || "Payment successful! Booking confirmed."
        );

        // Refresh bookings after showing the message
        await loadBookings();

    } catch (error) {
        showMessage(error.message, true);
        button.disabled = false;
        button.textContent = "Pay Now";
    }
}

// Cancel Booking
async function handleCancellation(button) {
    if (!localStorage.getItem("seatdesk_token")) {
        showMessage("Please login before cancelling.", true);
        return;
    }

    const bookingId = Number(button.dataset.bookingId);

    if (!Number.isInteger(bookingId) || bookingId <= 0) {
        showMessage("Invalid booking selected.", true);
        return;
    }

    const confirmed = window.confirm(
        `Are you sure you want to cancel Booking #${bookingId}?`
    );

    if (!confirmed) return;

    try {
        button.disabled = true;
        button.textContent = "Cancelling...";

        const result = await API.cancelBooking(bookingId);

        showMessage(
            result.message || "Booking cancelled successfully!"
        );

        await loadBookings();

    } catch (error) {
        showMessage(error.message, true);
        button.disabled = false;
        button.textContent = "Cancel Booking";
    }
}

// Load My Bookings and Dashboard
async function loadBookings() {
    if (!localStorage.getItem("seatdesk_token")) {
        bookingList.textContent = "Please login to view your bookings.";
        resetDashboard();
        return;
    }

    try {
        const data = await API.getMyBookings();
        const bookings = Array.isArray(data) ? data : (data.items || []);

        renderBookings(bookings);

        await loadDashboard(bookings);

    } catch (error) {
        bookingList.textContent = error.message;
        showMessage(error.message, true);
    }
}

// Display Bookings
function renderBookings(bookings) {
    bookingList.replaceChildren();

    if (!bookings.length) {
        bookingList.textContent = "No bookings found.";
        return;
    }

    bookings.forEach(booking => {
        const card = document.createElement("article");
        card.className = "booking-card";

        const status = String(booking.status || "").toLowerCase();

        let actionButtons = "";

        if (status === "held") {
            actionButtons += `
                <button
                    type="button"
                    data-action="pay"
                    data-booking-id="${escapeHTML(booking.id)}"
                >
                    Pay Now
                </button>
            `;
        }

        if (status === "held" || status === "confirmed") {
            actionButtons += `
                <button
                    type="button"
                    data-action="cancel"
                    data-booking-id="${escapeHTML(booking.id)}"
                >
                    Cancel Booking
                </button>
            `;
        }

        card.innerHTML = `
            <p><strong>Booking ID:</strong> ${escapeHTML(booking.id)}</p>
            <p><strong>Trip ID:</strong> ${escapeHTML(booking.trip_id)}</p>
            <p><strong>Status:</strong> ${escapeHTML(booking.status)}</p>
            <p><strong>Seats:</strong> ${escapeHTML(booking.seats)}</p>
            ${actionButtons}
        `;

        bookingList.appendChild(card);
    });
}

// Submit Listener
document.addEventListener("submit", async function (event) {
    const form = event.target;

    if (
        form.id !== "login-form" &&
        form.id !== "register-form" &&
        form.id !== "search-form" &&
        form.dataset.action !== "book"
    ) {
        return;
    }

    event.preventDefault();

    if (form.id === "register-form") {
        await handleRegistration(form);

    } else if (form.id === "login-form") {
        await handleLogin(form);

    } else if (form.id === "search-form") {
        await handleSearch(form);

    } else if (form.dataset.action === "book") {
        await handleBooking(form);
    }
});

// Payment, Cancellation and Logout Listener
document.addEventListener("click", async function (event) {
    if (event.target.closest("#logout-button")) {
        handleLogout();
        return;
    }

    const payButton = event.target.closest('button[data-action="pay"]');
    const cancelButton = event.target.closest('button[data-action="cancel"]');

    if (payButton) {
        await handlePayment(payButton);

    } else if (cancelButton) {
        await handleCancellation(cancelButton);
    }
});

// Initial Page Setup
updateAuthUI();

if (localStorage.getItem("seatdesk_token")) {
    loadBookings();
} else {
    bookingList.textContent = "Please login to view your bookings.";
    resetDashboard();
}