
import streamlit as st
import sqlite3
import pandas as pd
import hashlib
from datetime import datetime
from streamlit_geolocation import streamlit_geolocation

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="Mysuru Public Bus Tracking System",
    page_icon="🚌",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #ffffff;
    color: #172033;
}
h1, h2, h3, p, label, li {
    color: #172033 !important;
}
.stButton button {
    background-color: #123b70;
    color: white;
    border-radius: 8px;
}
[data-testid="stSidebar"] {
    background-color: #edf3fa;
}
</style>
""", unsafe_allow_html=True)

# ---------------- DATABASE ----------------

conn = sqlite3.connect("bus.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS buses (
    number TEXT PRIMARY KEY,
    start TEXT,
    destination TEXT,
    status TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password TEXT,
    role TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS delays (
    bus TEXT,
    reason TEXT,
    duration TEXT,
    date TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS feedback (
    name TEXT,
    bus TEXT,
    rating INTEGER,
    message TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS locations (
    bus TEXT,
    latitude REAL,
    longitude REAL,
    updated TEXT
)
""")

# Sample Mysuru buses
sample_buses = [
    ("101", "City Bus Stand", "Vijayanagar", "Running"),
    ("102", "City Bus Stand", "NIE College", "Running"),
    ("103", "Railway Station", "Devaraja Market", "Running"),
    ("104", "City Bus Stand", "Chamundi Hill", "Running")
]

for bus in sample_buses:
    cur.execute(
        "INSERT OR IGNORE INTO buses VALUES(?,?,?,?)", bus
    )

# Default admin account
admin_password = hashlib.sha256(
    "admin123".encode()
).hexdigest()

cur.execute(
    "INSERT OR IGNORE INTO users VALUES(?,?,?)",
    ("admin", admin_password, "admin")
)

conn.commit()

# ---------------- MYSURU LANDMARKS ----------------

landmarks = pd.DataFrame([
    {"Place": "Mysore Palace", "latitude": 12.3052, "longitude": 76.6552},
    {"Place": "City Bus Stand", "latitude": 12.3055, "longitude": 76.6558},
    {"Place": "Railway Station", "latitude": 12.3176, "longitude": 76.6450},
    {"Place": "St. Philomena's Church", "latitude": 12.3253, "longitude": 76.6590},
    {"Place": "Mysuru Zoo", "latitude": 12.3014, "longitude": 76.6640},
    {"Place": "Chamundi Hill", "latitude": 12.2723, "longitude": 76.6700},
    {"Place": "Kukkarahalli Lake", "latitude": 12.3165, "longitude": 76.6250},
    {"Place": "Vijayanagar", "latitude": 12.3390, "longitude": 76.6170}
])

# ---------------- HELPER FUNCTIONS ----------------

def get_buses():
    return cur.execute(
        "SELECT * FROM buses ORDER BY number"
    ).fetchall()


def get_location(bus_number):
    return cur.execute("""
        SELECT latitude, longitude, updated
        FROM locations
        WHERE bus=?
        ORDER BY rowid DESC LIMIT 1
    """, (bus_number,)).fetchone()


def show_mysuru_map(extra_location=None):
    st.subheader("📍 Mysuru City Map")

    map_data = landmarks[["latitude", "longitude"]].copy()

    if extra_location:
        bus_point = pd.DataFrame([{
            "latitude": extra_location[0],
            "longitude": extra_location[1]
        }])
        map_data = pd.concat(
            [map_data, bus_point], ignore_index=True
        )

    st.map(map_data, zoom=12)

    with st.expander("View Mysuru landmarks"):
        st.dataframe(
            landmarks[["Place"]],
            use_container_width=True,
            hide_index=True
        )


# ---------------- HEADER ----------------

st.title("🚌 Public Bus Tracking System")
st.subheader("Mysuru, Karnataka")
st.write(
    "A smart public transportation website "
    "for searching buses and viewing their locations."
)
st.divider()

# ---------------- NAVIGATION ----------------

menu = st.sidebar.radio(
    "MAIN MENU",
    [
        "Home",
        "Search Bus",
        "Driver GPS Tracking",
        "Passenger Live Tracking",
        "Report Bus Delay",
        "Feedback",
        "Register / Login",
        "Admin Dashboard"
    ]
)

# ---------------- HOME ----------------

if menu == "Home":

    st.header("Welcome to Mysuru Public Bus Tracking System")

    st.write("""
    This website helps passengers find bus routes,
    view available bus locations and report delays.

    Drivers can share their GPS location, allowing
    passengers to check the latest reported position.
    """)

    c1, c2, c3 = st.columns(3)

    c1.metric("Sample Buses", "4")
    c2.metric("City", "Mysuru")
    c3.metric("Platform", "Online")

    st.subheader("Our Features")

    st.write("""
    - Search buses and routes
    - Driver GPS location sharing
    - Passenger bus tracking
    - Report bus delays
    - Passenger feedback
    - User registration and login
    - Admin dashboard
    """)

    show_mysuru_map()

    st.subheader("Available Sample Routes")
    st.dataframe(
        pd.DataFrame(
            get_buses(),
            columns=["Bus Number", "Starting Point",
                     "Destination", "Status"]
        ),
        use_container_width=True,
        hide_index=True
    )


# ---------------- SEARCH BUS ----------------

elif menu == "Search Bus":

    st.header("🔎 Search for a Bus")

    query = st.text_input(
        "Enter bus number, starting point or destination"
    )

    buses = get_buses()

    if query:
        found = [
            b for b in buses
            if query.lower() in " ".join(b).lower()
        ]

        if found:
            for bus in found:
                st.subheader("Bus " + bus[0])
                st.write("Starting point:", bus[1])
                st.write("Destination:", bus[2])
                st.write("Current status:", bus[3])

                loc = get_location(bus[0])

                if loc:
                    st.write("Last updated:", loc[2])
                    show_mysuru_map((loc[0], loc[1]))
                else:
                    st.info("No driver location shared yet.")
        else:
            st.warning("No matching bus found.")

    else:
        st.info("Enter a bus number or route to search.")

    st.subheader("All Available Buses")

    st.dataframe(
        pd.DataFrame(
            buses,
            columns=["Bus Number", "Starting Point",
                     "Destination", "Status"]
        ),
        use_container_width=True,
        hide_index=True
    )


# ---------------- DRIVER GPS ----------------

elif menu == "Driver GPS Tracking":

    st.header("📍 Driver GPS Tracking")

    st.write(
        "Enter your bus number and allow location access "
        "to share your current GPS position."
    )

    bus_number = st.text_input("Enter your bus number")

    if st.button("Get My Current GPS Location"):

        if not bus_number:
            st.error("Please enter your bus number.")

        elif not cur.execute(
            "SELECT number FROM buses WHERE number=?",
            (bus_number,)
        ).fetchone():
            st.error("This bus number is not registered.")

        else:
            try:
                location = streamlit_geolocation()

                if isinstance(location, dict):
                    latitude = location.get("latitude")
                    longitude = location.get("longitude")

                    if latitude is not None and longitude is not None:
                        updated = str(datetime.now())

                        cur.execute("""
                            INSERT INTO locations
                            VALUES(?,?,?,?)
                        """, (
                            bus_number,
                            float(latitude),
                            float(longitude),
                            updated
                        ))

                        conn.commit()

                        st.success("Bus location saved successfully!")

                        st.write("Latitude:", latitude)
                        st.write("Longitude:", longitude)
                        st.write("Updated:", updated)

                        show_mysuru_map(
                            (float(latitude), float(longitude))
                        )

                    else:
                        st.warning(
                            "Location not received. "
                            "Allow location permission and try again."
                        )
                else:
                    st.warning(
                        "Location not available. "
                        "Press the location button and allow permission."
                    )

            except Exception as error:
                st.error("GPS error: " + str(error))

    st.info(
        "For best results, open this website in Chrome using HTTPS "
        "and allow location permission."
    )


# ---------------- PASSENGER TRACKING ----------------

elif menu == "Passenger Live Tracking":

    st.header("🚌 Passenger Live Tracking")

    bus_number = st.text_input(
        "Enter the bus number you want to track"
    )

    if st.button("Track Bus"):

        bus = cur.execute(
            "SELECT * FROM buses WHERE number=?",
            (bus_number,)
        ).fetchone()

        if not bus:
            st.error("Bus not found.")

        else:
            st.success("Bus found!")
            st.write("Route:", bus[1], "to", bus[2])
            st.write("Status:", bus[3])

            loc = get_location(bus_number)

            if loc:
                st.write("Last updated:", loc[2])
                st.write("Latitude:", loc[0])
                st.write("Longitude:", loc[1])

                show_mysuru_map((loc[0], loc[1]))
            else:
                st.warning(
                    "The driver has not shared a GPS location yet."
                )

    st.caption(
        "Passenger location is based on the driver's latest saved update. "
        "Press Track Bus again to refresh."
    )


# ---------------- REPORT DELAY ----------------

elif menu == "Report Bus Delay":

    st.header("⏰ Report Bus Delay")

    with st.form("delay_form"):

        bus_number = st.text_input("Bus number")

        duration = st.selectbox(
            "Delay duration",
            [
                "5-10 minutes",
                "10-20 minutes",
                "20-30 minutes",
                "More than 30 minutes"
            ]
        )

        reason = st.text_area("Reason for delay")

        submit = st.form_submit_button("Submit Report")

        if submit:

            if not bus_number or not reason:
                st.error("Please complete all fields.")

            else:
                cur.execute("""
                    INSERT INTO delays VALUES(?,?,?,?)
                """, (
                    bus_number,
                    reason,
                    duration,
                    str(datetime.now())
                ))

                conn.commit()
                st.success("Your delay report was submitted!")


# ---------------- FEEDBACK ----------------

elif menu == "Feedback":

    st.header("⭐ Passenger Feedback")

    with st.form("feedback_form"):

        name = st.text_input("Your name")
        bus_number = st.text_input("Bus number")
        rating = st.slider("Rate your experience", 1, 5, 5)
        message = st.text_area("Write your feedback")

        submit = st.form_submit_button("Submit Feedback")

        if submit:

            if not name or not message:
                st.error("Please enter your name and feedback.")

            else:
                cur.execute("""
                    INSERT INTO feedback VALUES(?,?,?,?)
                """, (name, bus_number, rating, message))

                conn.commit()
                st.success("Thank you for your feedback!")


# ---------------- REGISTER / LOGIN ----------------

elif menu == "Register / Login":

    st.header("👤 User Account")

    choice = st.radio(
        "Select an option",
        ["Register", "Login", "Logout"]
    )

    if choice == "Register":

        username = st.text_input("Create username")
        password = st.text_input(
            "Create password", type="password"
        )

        if st.button("Register"):

            if not username or not password:
                st.error("Enter username and password.")

            else:
                hashed = hashlib.sha256(
                    password.encode()
                ).hexdigest()

                try:
                    cur.execute(
                        "INSERT INTO users VALUES(?,?,?)",
                        (username, hashed, "user")
                    )
                    conn.commit()
                    st.success("Registration successful!")

                except sqlite3.IntegrityError:
                    st.error("Username already exists.")

    elif choice == "Login":

        username = st.text_input("Username")
        password = st.text_input(
            "Password", type="password"
        )

        if st.button("Login"):

            hashed = hashlib.sha256(
                password.encode()
            ).hexdigest()

            result = cur.execute("""
                SELECT role FROM users
                WHERE username=? AND password=?
            """, (username, hashed)).fetchone()

            if result:
                st.session_state.logged_in = username
                st.session_state.role = result[0]
                st.success("Login successful!")

            else:
                st.error("Incorrect username or password.")

    else:
        st.session_state.pop("logged_in", None)
        st.session_state.pop("role", None)
        st.success("Logged out.")


# ---------------- ADMIN DASHBOARD ----------------

elif menu == "Admin Dashboard":

    st.header("🔐 Admin Dashboard")

    st.info(
        "Demo admin username: admin\n\n"
        "Demo admin password: admin123\n\n"
        "Change these demo credentials before using real data."
    )

    username = st.text_input("Admin username")
    password = st.text_input(
        "Admin password", type="password"
    )

    if st.button("Admin Login"):

        hashed = hashlib.sha256(
            password.encode()
        ).hexdigest()

        result = cur.execute("""
            SELECT role FROM users
            WHERE username=? AND password=?
        """, (username, hashed)).fetchone()

        if result and result[0] == "admin":
            st.session_state.admin_access = True
            st.success("Admin login successful!")

        else:
            st.error("Invalid admin login.")

    if st.session_state.get("admin_access", False):

        st.divider()
        st.subheader("➕ Add New Bus")

        with st.form("add_bus_form"):

            number = st.text_input("Bus number")
            start = st.text_input("Starting point")
            destination = st.text_input("Destination")

            status = st.selectbox(
                "Bus status",
                ["Running", "Delayed", "Not Running"]
            )

            add = st.form_submit_button("Add Bus")

            if add:

                try:
                    cur.execute(
                        "INSERT INTO buses VALUES(?,?,?,?)",
                        (number, start, destination, status)
                    )

                    conn.commit()
                    st.success("Bus added successfully!")

                except sqlite3.IntegrityError:
                    st.error("Bus number already exists.")

        st.divider()
        st.subheader("✏️ Update Bus")

        all_buses = get_buses()

        if all_buses:

            selected_bus = st.selectbox(
                "Select bus",
                [b[0] for b in all_buses]
            )

            selected = next(
                b for b in all_buses if b[0] == selected_bus
            )

            new_status = st.selectbox(
                "Update status",
                ["Running", "Delayed", "Not Running"],
                index=["Running", "Delayed", "Not Running"].index(
                    selected[3]
                ) if selected[3] in
                ["Running", "Delayed", "Not Running"] else 0
            )

            if st.button("Save Bus Status"):

                cur.execute(
                    "UPDATE buses SET status=? WHERE number=?",
                    (new_status, selected_bus)
                )

                conn.commit()
                st.success("Bus status updated!")

            if st.button("Delete Selected Bus"):

                cur.execute(
                    "DELETE FROM buses WHERE number=?",
                    (selected_bus,)
                )

                conn.commit()
                st.success("Bus deleted. Refresh the page.")

        st.divider()

        st.subheader("📋 All Bus Records")

        st.dataframe(
            pd.DataFrame(
                get_buses(),
                columns=["Number", "Start", "Destination", "Status"]
            ),
            use_container_width=True,
            hide_index=True
        )

        st.subheader("⏰ Delay Reports")

        delay_data = cur.execute(
            "SELECT * FROM delays"
        ).fetchall()

        st.dataframe(
            pd.DataFrame(
                delay_data,
                columns=["Bus", "Reason", "Duration", "Date"]
            ),
            use_container_width=True,
            hide_index=True
        )

        st.subheader("⭐ Passenger Feedback")

        feedback_data = cur.execute(
            "SELECT * FROM feedback"
        ).fetchall()

        st.dataframe(
            pd.DataFrame(
                feedback_data,
                columns=["Name", "Bus", "Rating", "Message"]
            ),
            use_container_width=True,
            hide_index=True
        )

        st.subheader("📍 Latest GPS Records")

        location_data = cur.execute("""
            SELECT l.bus, l.latitude, l.longitude, l.updated
            FROM locations l
            INNER JOIN (
                SELECT bus, MAX(rowid) AS latest
                FROM locations GROUP BY bus
            ) x ON l.rowid=x.latest
        """).fetchall()

        st.dataframe(
            pd.DataFrame(
                location_data,
                columns=["Bus", "Latitude", "Longitude", "Updated"]
            ),
            use_container_width=True,
            hide_index=True
        )

        if st.button("Admin Logout"):
            st.session_state.admin_access = False
            st.success("Admin logged out.")

# ---------------- FOOTER ----------------

st.divider()
st.caption(
    "Public Bus Tracking System | Mysuru | College Community Project"
)
