
import streamlit as st
import sqlite3
import pandas as pd
import hashlib
from datetime import datetime
from streamlit_geolocation import streamlit_geolocation

st.set_page_config(
    page_title="Mysuru Public Bus Tracking System",
    page_icon="🚌",
    layout="wide"
)

# ---------------- DATABASE ----------------

conn = sqlite3.connect("bus.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS buses(
    number TEXT PRIMARY KEY,
    start TEXT,
    destination TEXT,
    status TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS locations(
    bus TEXT PRIMARY KEY,
    latitude REAL,
    longitude REAL,
    updated TEXT
)
""")

# Upgrade an older locations table without deleting its records
columns = [
    row[1] for row in cur.execute(
        "PRAGMA table_info(locations)"
    ).fetchall()
]

if "driver_id" not in columns:
    cur.execute(
        "ALTER TABLE locations ADD COLUMN driver_id TEXT"
    )

cur.execute("""
CREATE TABLE IF NOT EXISTS delays(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bus TEXT,
    reason TEXT,
    duration TEXT,
    date TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS feedback(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    bus TEXT,
    rating INTEGER,
    message TEXT,
    date TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS users(
    username TEXT PRIMARY KEY,
    password TEXT,
    role TEXT
)
""")

conn.commit()

# ---------------- SAMPLE BUS ROUTES ----------------

sample_buses = [
    ("101", "City Bus Stand", "Vijayanagar", "On Time"),
    ("102", "City Bus Stand", "NIE College", "On Time"),
    ("103", "Railway Station", "Devaraja Market", "On Time"),
    ("104", "City Bus Stand", "Chamundi Hill", "On Time")
]

for bus in sample_buses:
    cur.execute(
        "INSERT OR IGNORE INTO buses VALUES(?,?,?,?)",
        bus
    )

conn.commit()

# ---------------- DRIVER ID MAPPING ----------------

DRIVER_TO_BUS = {
    "DRV101": "101",
    "DRV102": "102",
    "DRV103": "103",
    "DRV104": "104"
}

# ---------------- MYSURU LANDMARKS ----------------

landmarks = pd.DataFrame({
    "latitude": [
        12.3052,
        12.3055,
        12.3176,
        12.3253,
        12.3014,
        12.2723,
        12.3165,
        12.3390
    ],
    "longitude": [
        76.6552,
        76.6558,
        76.6450,
        76.6590,
        76.6640,
        76.6700,
        76.6250,
        76.6170
    ]
})

# ---------------- DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background-color: #ffffff;
    color: #111111;
}
h1, h2, h3, h4, p, label {
    color: #111111 !important;
}
.stButton button {
    background-color: #123c69;
    color: white;
    border-radius: 7px;
    font-weight: bold;
}
[data-testid="stSidebar"] {
    background-color: #eaf2f8;
}
</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ----------------

st.title("🚌 Mysuru Public Bus Tracking System")

st.write(
    "A smart public bus tracking system for passengers "
    "and drivers in Mysuru."
)

st.divider()

# ---------------- SIDEBAR ----------------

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
    The Public Bus Tracking System helps passengers
    obtain bus information and view the latest available
    bus location in Mysuru.

    Drivers can share their GPS location using their
    assigned Driver ID. Passengers can enter the bus
    number to view its latest location.
    """)

    st.subheader("Main Features")

    col1, col2 = st.columns(2)

    with col1:
        st.info("🚌 Search buses and routes")
        st.info("📍 Driver GPS location sharing")
        st.info("🗺️ Passenger bus tracking")

    with col2:
        st.info("⏰ Report bus delays")
        st.info("⭐ Passenger feedback")
        st.info("⚙️ Admin dashboard")

    st.subheader("Available Bus Routes")

    buses = pd.read_sql_query(
        "SELECT * FROM buses",
        conn
    )

    st.dataframe(
        buses,
        use_container_width=True
    )

    st.subheader("Mysuru City Map")

    st.map(landmarks, zoom=12)

    st.subheader("Important Mysuru Locations")

    st.write("""
    - Mysore Palace
    - City Bus Stand
    - Railway Station
    - St. Philomena's Church
    - Mysuru Zoo
    - Chamundi Hill
    - Kukkarahalli Lake
    - Vijayanagar
    """)

# ---------------- SEARCH BUS ----------------

elif menu == "Search Bus":

    st.header("🔍 Search Bus")

    buses = pd.read_sql_query(
        "SELECT * FROM buses",
        conn
    )

    search = st.text_input(
        "Enter Bus Number, Starting Point or Destination"
    )

    if search:

        result = buses[
            buses.astype(str).apply(
                lambda row: row.str.contains(
                    search,
                    case=False,
                    na=False
                ).any(),
                axis=1
            )
        ]

        if not result.empty:

            st.success("Matching bus details found!")

            st.dataframe(
                result,
                use_container_width=True
            )

        else:
            st.warning("No matching bus found.")

    else:

        st.subheader("All Available Buses")

        st.dataframe(
            buses,
            use_container_width=True
        )

# ---------------- DRIVER GPS TRACKING ----------------

elif menu == "Driver GPS Tracking":

    st.header("📍 Driver GPS Tracking")

    st.write(
        "Enter your assigned Driver ID to share your bus location."
    )

    driver_id = st.text_input(
        "Enter Driver ID"
    ).strip().upper()

    if driver_id:

        if driver_id in DRIVER_TO_BUS:

            bus_number = DRIVER_TO_BUS[driver_id]

            st.success("Driver ID verified!")

            st.write(
                "Your Assigned Bus Number:",
                bus_number
            )

            st.info(
                "Allow location permission when your browser asks."
            )

            location = streamlit_geolocation()

            if (
                location
                and location.get("latitude") is not None
                and location.get("longitude") is not None
            ):

                latitude = location["latitude"]
                longitude = location["longitude"]

                st.success("GPS location detected!")

                st.write("Latitude:", latitude)
                st.write("Longitude:", longitude)

                if st.button("Update My Location"):

                    updated_time = datetime.now().strftime(
                        "%d-%m-%Y %H:%M:%S"
                    )

                    cur.execute("""
                        INSERT OR REPLACE INTO locations
                        (bus, driver_id, latitude, longitude, updated)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        bus_number,
                        driver_id,
                        latitude,
                        longitude,
                        updated_time
                    ))

                    conn.commit()

                    st.success(
                        "Your location has been shared with passengers!"
                    )

            else:

                st.warning(
                    "GPS location not detected. "
                    "Allow location access and try again."
                )

        else:

            st.error("Invalid Driver ID.")

    st.caption(
        "Sample Driver IDs: DRV101, DRV102, DRV103, DRV104"
    )

# ---------------- PASSENGER LIVE TRACKING ----------------

elif menu == "Passenger Live Tracking":

    st.header("🗺️ Passenger Live Bus Tracking")

    st.write(
        "Enter the bus number to view its latest GPS location."
    )

    bus_number = st.text_input(
        "Enter Bus Number"
    ).strip()

    if st.button("Track Bus"):

        if bus_number:

            bus_info = cur.execute(
                "SELECT * FROM buses WHERE number=?",
                (bus_number,)
            ).fetchone()

            location = cur.execute("""
                SELECT driver_id, latitude, longitude, updated
                FROM locations
                WHERE bus=?
            """, (bus_number,)).fetchone()

            if bus_info:

                st.subheader("Bus Information")

                st.write("Bus Number:", bus_info[0])
                st.write("Starting Point:", bus_info[1])
                st.write("Destination:", bus_info[2])
                st.write("Bus Status:", bus_info[3])

            else:

                st.warning("Bus number not found.")

            if location:

                st.success("Latest bus location found!")

                st.write("Driver ID:", location[0])
                st.write("Last Updated:", location[3])

                map_data = pd.DataFrame({
                    "latitude": [location[1]],
                    "longitude": [location[2]]
                })

                st.subheader("Bus Location on Map")

                st.map(map_data, zoom=13)

                st.caption(
                    "This is the latest location shared by the driver."
                )

            else:

                st.warning(
                    "This bus driver has not shared a GPS location yet."
                )

        else:

            st.error("Please enter a bus number.")

# ---------------- REPORT BUS DELAY ----------------

elif menu == "Report Bus Delay":

    st.header("⏰ Report Bus Delay")

    bus = st.text_input("Bus Number")

    reason_option = st.selectbox(
        "Reason for Delay",
        [
            "Traffic",
            "Road Construction",
            "Vehicle Problem",
            "Weather Conditions",
            "Other"
        ]
    )

    if reason_option == "Other":

        reason = st.text_input("Enter Other Reason")

    else:

        reason = reason_option

    duration = st.selectbox(
        "Delay Duration",
        [
            "5-10 minutes",
            "10-20 minutes",
            "20-30 minutes",
            "Above 30 minutes"
        ]
    )

    if st.button("Submit Delay Report"):

        if bus.strip() and reason.strip():

            cur.execute("""
                INSERT INTO delays
                (bus, reason, duration, date)
                VALUES (?, ?, ?, ?)
            """, (
                bus.strip(),
                reason,
                duration,
                datetime.now().strftime("%d-%m-%Y %H:%M")
            ))

            conn.commit()

            st.success(
                "Delay report submitted successfully!"
            )

        else:

            st.error("Please fill all details.")

# ---------------- FEEDBACK ----------------

elif menu == "Feedback":

    st.header("⭐ Passenger Feedback")

    name = st.text_input("Your Name")

    bus = st.text_input("Bus Number")

    rating = st.slider(
        "Rate the Bus Service",
        1,
        5,
        5
    )

    message = st.text_area("Your Feedback")

    if st.button("Submit Feedback"):

        if name.strip() and bus.strip() and message.strip():

            cur.execute("""
                INSERT INTO feedback
                (name, bus, rating, message, date)
                VALUES (?, ?, ?, ?, ?)
            """, (
                name,
                bus,
                rating,
                message,
                datetime.now().strftime("%d-%m-%Y %H:%M")
            ))

            conn.commit()

            st.success(
                "Thank you for your feedback!"
            )

        else:

            st.error("Please fill in all details.")

# ---------------- REGISTER AND LOGIN ----------------

elif menu == "Register / Login":

    st.header("👤 Passenger Registration and Login")

    tab1, tab2 = st.tabs([
        "Register",
        "Login"
    ])

    with tab1:

        st.subheader("Create Account")

        username = st.text_input(
            "Choose Username",
            key="register_username"
        )

        password = st.text_input(
            "Choose Password",
            type="password",
            key="register_password"
        )

        if st.button("Register Account"):

            if username.strip() and password:

                hashed = hashlib.sha256(
                    password.encode()
                ).hexdigest()

                try:

                    cur.execute("""
                        INSERT INTO users
                        VALUES (?, ?, ?)
                    """, (
                        username.strip(),
                        hashed,
                        "Passenger"
                    ))

                    conn.commit()

                    st.success(
                        "Registration completed successfully!"
                    )

                except sqlite3.IntegrityError:

                    st.error("Username already exists.")

            else:

                st.error("Enter username and password.")

    with tab2:

        st.subheader("Passenger Login")

        login_username = st.text_input(
            "Username",
            key="login_username"
        )

        login_password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button("Login"):

            hashed = hashlib.sha256(
                login_password.encode()
            ).hexdigest()

            user = cur.execute("""
                SELECT username
                FROM users
                WHERE username=? AND password=?
            """, (
                login_username.strip(),
                hashed
            )).fetchone()

            if user:

                st.success(
                    "Welcome, " + user[0] + "!"
                )

            else:

                st.error("Invalid username or password.")

# ---------------- ADMIN DASHBOARD ----------------

elif menu == "Admin Dashboard":

    st.header("⚙️ Admin Dashboard")

    admin_username = st.text_input(
        "Admin Username"
    )

    admin_password = st.text_input(
        "Admin Password",
        type="password"
    )

    if st.button("Admin Login"):

        if (
            admin_username == "admin"
            and admin_password == "admin123"
        ):

            st.session_state["admin_access"] = True

        else:

            st.error("Invalid admin details.")

    if st.session_state.get("admin_access", False):

        st.success("Admin Login Successful!")

        # ADD BUS

        st.subheader("➕ Add New Bus")

        new_number = st.text_input(
            "New Bus Number"
        )

        new_start = st.text_input(
            "Starting Point"
        )

        new_destination = st.text_input(
            "Destination"
        )

        if st.button("Add Bus"):

            if (
                new_number.strip()
                and new_start.strip()
                and new_destination.strip()
            ):

                try:

                    cur.execute("""
                        INSERT INTO buses
                        VALUES (?, ?, ?, ?)
                    """, (
                        new_number.strip(),
                        new_start.strip(),
                        new_destination.strip(),
                        "On Time"
                    ))

                    conn.commit()

                    st.success("New bus added successfully!")

                except sqlite3.IntegrityError:

                    st.error("Bus number already exists.")

            else:

                st.error("Fill all bus details.")

        st.divider()

        # EDIT BUS

        st.subheader("✏️ Edit Bus Details")

        buses = pd.read_sql_query(
            "SELECT * FROM buses",
            conn
        )

        if not buses.empty:

            selected = st.selectbox(
                "Select Bus to Edit",
                buses["number"].tolist(),
                key="edit_bus"
            )

            old = cur.execute(
                "SELECT * FROM buses WHERE number=?",
                (selected,)
            ).fetchone()

            edit_start = st.text_input(
                "Edit Starting Point",
                value=old[1]
            )

            edit_destination = st.text_input(
                "Edit Destination",
                value=old[2]
            )

            statuses = [
                "On Time",
                "Delayed",
                "Not Running"
            ]

            edit_status = st.selectbox(
                "Edit Bus Status",
                statuses,
                index=statuses.index(old[3])
                if old[3] in statuses else 0
            )

            if st.button("Save Bus Changes"):

                cur.execute("""
                    UPDATE buses
                    SET start=?, destination=?, status=?
                    WHERE number=?
                """, (
                    edit_start,
                    edit_destination,
                    edit_status,
                    selected
                ))

                conn.commit()

                st.success("Bus details updated!")

        st.divider()

        # DELETE BUS

        st.subheader("🗑️ Delete Bus")

        buses = pd.read_sql_query(
            "SELECT * FROM buses",
            conn
        )

        if not buses.empty:

            delete_number = st.selectbox(
                "Select Bus to Delete",
                buses["number"].tolist(),
                key="delete_bus"
            )

            if st.button("Delete Bus"):

                cur.execute(
                    "DELETE FROM buses WHERE number=?",
                    (delete_number,)
                )

                conn.commit()

                st.success("Bus deleted!")

        st.divider()

        # BUS RECORDS

        st.subheader("🚌 All Bus Records")

        st.dataframe(
            pd.read_sql_query(
                "SELECT * FROM buses",
                conn
            ),
            use_container_width=True
        )

        # GPS RECORDS

        st.subheader("📍 Driver GPS Records")

        st.dataframe(
            pd.read_sql_query(
                "SELECT * FROM locations",
                conn
            ),
            use_container_width=True
        )

        # DELAY REPORTS

        st.subheader("⏰ Passenger Delay Reports")

        st.dataframe(
            pd.read_sql_query(
                "SELECT * FROM delays ORDER BY id DESC",
                conn
            ),
            use_container_width=True
        )

        # FEEDBACK RECORDS

        st.subheader("⭐ Passenger Feedback Records")

        st.dataframe(
            pd.read_sql_query(
                "SELECT * FROM feedback ORDER BY id DESC",
                conn
            ),
            use_container_width=True
        )

        # REGISTERED USERS

        st.subheader("👤 Registered Passengers")

        st.dataframe(
            pd.read_sql_query(
                "SELECT username, role FROM users",
                conn
            ),
            use_container_width=True
        )

        if st.button("Admin Logout"):

            st.session_state["admin_access"] = False
            st.rerun()

# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "Mysuru Public Bus Tracking System | Community Project | 2026-27"
)
