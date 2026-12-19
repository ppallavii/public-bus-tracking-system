
import streamlit as st
import sqlite3
import pandas as pd
import folium
import hashlib
from datetime import datetime
from streamlit_folium import st_folium
from streamlit_geolocation import streamlit_geolocation

# ==================================================
# PAGE SETTINGS
# ==================================================

st.set_page_config(
    page_title="Mysuru Public Bus Tracking System",
    page_icon="🚌",
    layout="wide"
)

DB_NAME = "bus_tracking.db"

# ==================================================
# DATABASE
# ==================================================

def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def setup_database():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS buses (
            bus_no TEXT PRIMARY KEY,
            start TEXT,
            destination TEXT,
            status TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bus_no TEXT,
            latitude REAL,
            longitude REAL,
            updated TEXT,
            driver_id TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS delays (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bus_no TEXT,
            reason TEXT,
            description TEXT,
            date TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            message TEXT,
            date TEXT
        )
    """)

    # Read existing database columns
    def columns(table):
        return [
            row[1] for row in
            cur.execute(f"PRAGMA table_info({table})").fetchall()
        ]

    # Support older locations table
    location_columns = columns("locations")

    if "bus_no" not in location_columns:
        cur.execute("ALTER TABLE locations ADD COLUMN bus_no TEXT")

    location_columns = columns("locations")

    if "driver_id" not in location_columns:
        cur.execute("ALTER TABLE locations ADD COLUMN driver_id TEXT")

    if "updated" not in location_columns:
        cur.execute("ALTER TABLE locations ADD COLUMN updated TEXT")

    # Copy old bus values into bus_no
    if "bus" in location_columns:
        cur.execute("""
            UPDATE locations
            SET bus_no = bus
            WHERE bus_no IS NULL OR bus_no = ''
        """)

    delay_columns = columns("delays")
    if "date" not in delay_columns:
        cur.execute("ALTER TABLE delays ADD COLUMN date TEXT")

    feedback_columns = columns("feedback")
    if "date" not in feedback_columns:
        cur.execute("ALTER TABLE feedback ADD COLUMN date TEXT")

    # Sample bus routes
    sample_buses = [
        ("101", "City Bus Stand", "Vijayanagar", "Available"),
        ("102", "City Bus Stand", "NIE College", "Available"),
        ("103", "Railway Station", "Devaraja Market", "Available"),
        ("104", "City Bus Stand", "Chamundi Hill", "Available")
    ]

    for bus in sample_buses:
        cur.execute("""
            INSERT OR IGNORE INTO buses
            (bus_no, start, destination, status)
            VALUES (?, ?, ?, ?)
        """, bus)

    conn.commit()
    conn.close()

setup_database()

# ==================================================
# DATABASE FUNCTIONS
# ==================================================

def get_buses():
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT * FROM buses ORDER BY bus_no",
        conn
    )
    conn.close()
    return df

def save_location(bus_no, latitude, longitude, driver_id):
    conn = get_connection()
    cur = conn.cursor()

    available_columns = [
        row[1] for row in
        cur.execute("PRAGMA table_info(locations)").fetchall()
    ]

    now = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")

    values = {
        "bus_no": bus_no,
        "bus": bus_no,
        "latitude": latitude,
        "longitude": longitude,
        "updated": now,
        "driver_id": driver_id
    }

    insert_values = {
        key: value for key, value in values.items()
        if key in available_columns
    }

    names = list(insert_values.keys())
    placeholders = ", ".join(["?"] * len(names))
    column_names = ", ".join(names)

    cur.execute(
        f"INSERT INTO locations ({column_names}) VALUES ({placeholders})",
        list(insert_values.values())
    )

    conn.commit()
    conn.close()

def get_latest_location(bus_no):
    conn = get_connection()
    cur = conn.cursor()

    available_columns = [
        row[1] for row in
        cur.execute("PRAGMA table_info(locations)").fetchall()
    ]

    if "bus_no" in available_columns and "bus" in available_columns:
        condition = "(bus_no = ? OR bus = ?)"
        parameters = (bus_no, bus_no)
    elif "bus_no" in available_columns:
        condition = "bus_no = ?"
        parameters = (bus_no,)
    elif "bus" in available_columns:
        condition = "bus = ?"
        parameters = (bus_no,)
    else:
        conn.close()
        return None

    driver_expression = (
        "driver_id" if "driver_id" in available_columns
        else "NULL"
    )
    updated_expression = (
        "updated" if "updated" in available_columns
        else "NULL"
    )

    cur.execute(f"""
        SELECT latitude, longitude,
               {updated_expression}, {driver_expression}
        FROM locations
        WHERE {condition}
        ORDER BY rowid DESC
        LIMIT 1
    """, parameters)

    result = cur.fetchone()
    conn.close()
    return result

def password_hash(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ==================================================
# MYSURU MAP
# ==================================================

def show_mysuru_map(bus_location=None, map_key="mysuru_map"):
    city_map = folium.Map(
        location=[12.3052, 76.6552],
        zoom_start=12,
        tiles="OpenStreetMap"
    )

    landmarks = [
        ("Mysore Palace", 12.3052, 76.6552),
        ("City Bus Stand", 12.3055, 76.6558),
        ("Railway Station", 12.3176, 76.6450),
        ("St Philomena's Church", 12.3253, 76.6590),
        ("Mysuru Zoo", 12.3014, 76.6640),
        ("Chamundi Hill", 12.2723, 76.6700),
        ("Kukkarahalli Lake", 12.3165, 76.6250),
        ("Vijayanagar", 12.3390, 76.6170)
    ]

    for name, lat, lon in landmarks:
        folium.Marker(
            [lat, lon],
            popup=name,
            tooltip=name,
            icon=folium.Icon(color="blue", icon="info-sign")
        ).add_to(city_map)

    if bus_location:
        lat, lon, bus_no, updated = bus_location

        folium.Marker(
            [lat, lon],
            popup=f"Bus {bus_no}<br>Last updated: {updated}",
            tooltip=f"Bus {bus_no} - Last known location",
            icon=folium.Icon(color="red", icon="bus")
        ).add_to(city_map)

        city_map.location = [lat, lon]
        city_map.zoom_start = 14

    st_folium(
        city_map,
        width=None,
        height=500,
        use_container_width=True,
        key=map_key
    )

# ==================================================
# DESIGN
# ==================================================

st.markdown("""
<style>
.stApp {
    background-color: white;
    color: #172033;
}
h1, h2, h3, p, label {
    color: #172033 !important;
}
[data-testid="stSidebar"] {
    background-color: #f1f5f9;
}
.stButton > button {
    background-color: #123b70;
    color: white !important;
    border-radius: 8px;
    border: none;
    padding: 9px 18px;
}
.stButton > button p {
    color: white !important;
}
input, textarea {
    color: #172033 !important;
}
</style>
""", unsafe_allow_html=True)

# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.title("🚌 Mysuru Bus Tracker")

page = st.sidebar.radio(
    "Select Page",
    [
        "Home",
        "Search Bus",
        "Driver GPS Tracking",
        "Passenger Live Tracking",
        "Report Bus Delay",
        "Passenger Feedback",
        "Register / Login",
        "Admin Dashboard"
    ]
)

# ==================================================
# HOME
# ==================================================

if page == "Home":
    st.title("🚌 Mysuru Public Bus Tracking System")

    st.subheader("Track public buses in Mysuru")

    st.write("""
    This website helps passengers find bus routes and view the
    latest location shared by the bus driver.

    **Main Features**
    - Search buses by bus number.
    - Driver GPS location sharing.
    - View the last updated bus location on a map.
    - Report bus delays.
    - Submit passenger feedback.
    - Admin dashboard for managing bus information.
    """)

    st.subheader("Mysuru City Map")
    show_mysuru_map(map_key="home_map")

    st.subheader("Available Bus Routes")
    st.dataframe(
        get_buses(),
        use_container_width=True,
        hide_index=True
    )

# ==================================================
# SEARCH BUS
# ==================================================

elif page == "Search Bus":
    st.title("🔎 Search Bus")

    buses = get_buses()
    bus_no = st.text_input("Enter Bus Number")

    if st.button("Search Bus"):
        result = buses[buses["bus_no"] == bus_no.strip()]

        if not result.empty:
            st.success("Bus found")
            st.dataframe(
                result,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.error("Bus not found")

    st.subheader("All Available Bus Routes")
    st.dataframe(
        buses,
        use_container_width=True,
        hide_index=True
    )

# ==================================================
# DRIVER GPS TRACKING
# ==================================================

elif page == "Driver GPS Tracking":
    st.title("📍 Driver GPS Tracking")

    st.info(
        "Choose Real GPS to use your actual phone location, "
        "or Demo GPS to demonstrate a bus location in Mysuru."
    )

    driver_bus = {
        "DRV101": "101",
        "DRV102": "102",
        "DRV103": "103",
        "DRV104": "104"
    }

    driver_id_input = st.text_input(
        "Enter Driver ID (Example: DRV101)"
    )

    driver_id = driver_id_input.strip().upper()

    if driver_id in driver_bus:
        bus_no = driver_bus[driver_id]

        st.success(f"You are assigned to Bus {bus_no}")

        mode = st.radio(
            "Select GPS Mode",
            ["Real GPS", "Demo GPS (Mysuru)"]
        )

        # REAL GPS
        if mode == "Real GPS":
            st.write("Allow location access in your browser.")

            location = streamlit_geolocation()

            if location and location.get("latitude") is not None:
                latitude = location["latitude"]
                longitude = location["longitude"]

                st.write(f"Latitude: {latitude}")
                st.write(f"Longitude: {longitude}")

                if st.button("Save Real GPS Location"):
                    save_location(
                        bus_no,
                        latitude,
                        longitude,
                        driver_id
                    )
                    st.success("Real GPS location saved successfully.")
                    st.info(
                        "Passengers can see this last saved location."
                    )
            else:
                st.warning(
                    "Location not received. Allow location permission "
                    "and try again."
                )

        # DEMO GPS
        else:
            demo_routes = {
                "101": [
                    (12.3055, 76.6558),
                    (12.3120, 76.6490),
                    (12.3200, 76.6350),
                    (12.3300, 76.6250),
                    (12.3390, 76.6170)
                ],
                "102": [
                    (12.3055, 76.6558),
                    (12.3100, 76.6500),
                    (12.3200, 76.6450),
                    (12.3300, 76.6400)
                ],
                "103": [
                    (12.3176, 76.6450),
                    (12.3130, 76.6500),
                    (12.3090, 76.6540),
                    (12.3052, 76.6552)
                ],
                "104": [
                    (12.3055, 76.6558),
                    (12.2950, 76.6600),
                    (12.2850, 76.6650),
                    (12.2723, 76.6700)
                ]
            }

            route = demo_routes[bus_no]

            st.write("Move the slider to select a demo location.")

            position = st.slider(
                "Move bus along the Mysuru route",
                min_value=0,
                max_value=len(route) - 1,
                value=0,
                key=f"demo_position_{bus_no}"
            )

            latitude, longitude = route[position]

            st.write(f"Demo Latitude: {latitude}")
            st.write(f"Demo Longitude: {longitude}")

            if st.button("Update Demo Bus Location"):
                save_location(
                    bus_no,
                    latitude,
                    longitude,
                    driver_id
                )
                st.success(
                    f"Demo location for Bus {bus_no} saved successfully!"
                )
                st.info(
                    "Open Passenger Live Tracking and enter this bus number."
                )

            st.caption(
                "Demo GPS uses sample Mysuru coordinates. "
                "It is not the real location of a bus."
            )

    elif driver_id:
        st.error("Invalid Driver ID")

    st.caption(
        "Sample Driver IDs: DRV101, DRV102, DRV103, DRV104"
    )

# ==================================================
# PASSENGER LIVE TRACKING
# ==================================================

elif page == "Passenger Live Tracking":
    st.title("🗺️ Passenger Live Tracking")

    st.write(
        "Enter your bus number to view its latest saved GPS location."
    )

    bus_no = st.text_input(
        "Enter Bus Number",
        key="passenger_bus"
    )

    if st.button("Show Bus Location"):
        st.session_state["selected_bus"] = bus_no.strip()

    selected_bus = st.session_state.get("selected_bus", "")

    if selected_bus:
        buses = get_buses()
        bus_info = buses[buses["bus_no"] == selected_bus]

        if bus_info.empty:
            st.error("Bus number not found.")

        else:
            st.subheader(f"Bus {selected_bus}")

            st.write(
                f"Route: {bus_info.iloc[0]['start']} "
                f"to {bus_info.iloc[0]['destination']}"
            )

            latest = get_latest_location(selected_bus)

            if latest:
                latitude, longitude, updated, driver_id = latest

                st.success("Last known GPS location found.")

                col1, col2 = st.columns(2)

                col1.metric(
                    "Latitude",
                    f"{latitude:.6f}"
                )

                col2.metric(
                    "Longitude",
                    f"{longitude:.6f}"
                )

                st.write(
                    f"**Last updated:** {updated or 'Time unavailable'}"
                )

                st.write(
                    f"**Driver ID:** {driver_id or 'Not available'}"
                )

                show_mysuru_map(
                    (latitude, longitude, selected_bus, updated),
                    map_key="passenger_map"
                )

            else:
                st.warning(
                    "No GPS location has been shared for this bus yet."
                )
                st.write("Showing Mysuru map and landmarks.")
                show_mysuru_map(map_key="passenger_empty_map")

            if st.button("Refresh Latest Location"):
                st.rerun()

# ==================================================
# REPORT BUS DELAY
# ==================================================

elif page == "Report Bus Delay":
    st.title("⏰ Report Bus Delay")

    buses = get_buses()
    bus_options = buses["bus_no"].tolist()

    with st.form("delay_form"):
        bus_no = st.selectbox(
            "Select Bus Number",
            bus_options
        )

        reason = st.selectbox(
            "Reason for Delay",
            [
                "Traffic",
                "Mechanical Problem",
                "Weather",
                "Road Work",
                "Other"
            ]
        )

        description = st.text_area("Additional Details")

        submitted = st.form_submit_button("Submit Delay Report")

    if submitted:
        conn = get_connection()

        conn.execute("""
            INSERT INTO delays (bus_no, reason, description, date)
            VALUES (?, ?, ?, ?)
        """, (
            bus_no,
            reason,
            description,
            datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")
        ))

        conn.commit()
        conn.close()

        st.success("Your delay report has been submitted.")

# ==================================================
# PASSENGER FEEDBACK
# ==================================================

elif page == "Passenger Feedback":
    st.title("💬 Passenger Feedback")

    with st.form("feedback_form"):
        username = st.text_input("Your Name")
        message = st.text_area("Enter Your Feedback")

        submitted = st.form_submit_button("Submit Feedback")

    if submitted:
        if username.strip() and message.strip():
            conn = get_connection()

            conn.execute("""
                INSERT INTO feedback (username, message, date)
                VALUES (?, ?, ?)
            """, (
                username,
                message,
                datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")
            ))

            conn.commit()
            conn.close()

            st.success("Thank you for your feedback.")

        else:
            st.error("Please enter your name and feedback.")

# ==================================================
# REGISTER / LOGIN
# ==================================================

elif page == "Register / Login":
    st.title("👤 Passenger Register / Login")

    option = st.radio(
        "Choose Option",
        ["Register", "Login"]
    )

    username = st.text_input("Username")
    password = st.text_input(
        "Password",
        type="password"
    )

    if option == "Register":
        if st.button("Create Account"):
            if username.strip() and password:
                conn = get_connection()

                try:
                    conn.execute("""
                        INSERT INTO users (username, password)
                        VALUES (?, ?)
                    """, (
                        username.strip(),
                        password_hash(password)
                    ))

                    conn.commit()
                    st.success("Account created successfully.")

                except sqlite3.IntegrityError:
                    st.error("Username already exists.")

                finally:
                    conn.close()

            else:
                st.error("Enter both username and password.")

    else:
        if st.button("Login"):
            conn = get_connection()
            cur = conn.cursor()

            cur.execute("""
                SELECT * FROM users
                WHERE username = ? AND password = ?
            """, (
                username.strip(),
                password_hash(password)
            ))

            user = cur.fetchone()
            conn.close()

            if user:
                st.success(f"Welcome, {username}!")
            else:
                st.error("Invalid username or password.")

# ==================================================
# ADMIN DASHBOARD
# ==================================================

elif page == "Admin Dashboard":
    st.title("🔐 Admin Dashboard")

    if "admin_logged_in" not in st.session_state:
        st.session_state["admin_logged_in"] = False

    if not st.session_state["admin_logged_in"]:
        admin_user = st.text_input("Admin Username")

        admin_password = st.text_input(
            "Admin Password",
            type="password"
        )

        if st.button("Admin Login"):
            if (
                admin_user == "admin"
                and admin_password == "admin123"
            ):
                st.session_state["admin_logged_in"] = True
                st.rerun()
            else:
                st.error("Incorrect admin login.")

    else:
        if st.button("Admin Logout"):
            st.session_state["admin_logged_in"] = False
            st.rerun()

        st.subheader("Add New Bus")

        with st.form("add_bus_form"):
            new_bus = st.text_input("Bus Number")
            start = st.text_input("Starting Point")
            destination = st.text_input("Destination")

            status = st.selectbox(
                "Bus Status",
                ["Available", "Delayed", "Not Available"]
            )

            add_bus = st.form_submit_button("Add Bus")

        if add_bus:
            if (
                new_bus.strip()
                and start.strip()
                and destination.strip()
            ):
                conn = get_connection()

                try:
                    conn.execute("""
                        INSERT INTO buses
                        (bus_no, start, destination, status)
                        VALUES (?, ?, ?, ?)
                    """, (
                        new_bus.strip(),
                        start.strip(),
                        destination.strip(),
                        status
                    ))

                    conn.commit()
                    st.success("Bus added successfully.")

                except sqlite3.IntegrityError:
                    st.error("This bus number already exists.")

                finally:
                    conn.close()

            else:
                st.error("Fill all bus details.")

        st.subheader("All Buses")

        buses = get_buses()

        st.dataframe(
            buses,
            use_container_width=True,
            hide_index=True
        )

        if not buses.empty:
            st.subheader("Update Bus Status")

            selected = st.selectbox(
                "Select Bus",
                buses["bus_no"].tolist()
            )

            new_status = st.selectbox(
                "New Status",
                ["Available", "Delayed", "Not Available"]
            )

            if st.button("Update Status"):
                conn = get_connection()

                conn.execute(
                    "UPDATE buses SET status=? WHERE bus_no=?",
                    (new_status, selected)
                )

                conn.commit()
                conn.close()

                st.success("Bus status updated.")
                st.rerun()

            st.subheader("Delete Bus")

            delete_bus = st.selectbox(
                "Choose Bus to Delete",
                buses["bus_no"].tolist(),
                key="delete_bus"
            )

            if st.button("Delete Selected Bus"):
                conn = get_connection()

                conn.execute(
                    "DELETE FROM buses WHERE bus_no=?",
                    (delete_bus,)
                )

                conn.commit()
                conn.close()

                st.success("Bus deleted.")
                st.rerun()

        conn = get_connection()

        st.subheader("Latest GPS Records")

        gps_df = pd.read_sql_query(
            "SELECT * FROM locations ORDER BY rowid DESC",
            conn
        )

        st.dataframe(
            gps_df,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Bus Delay Reports")

        delay_df = pd.read_sql_query(
            "SELECT * FROM delays ORDER BY rowid DESC",
            conn
        )

        st.dataframe(
            delay_df,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Passenger Feedback")

        feedback_df = pd.read_sql_query(
            "SELECT * FROM feedback ORDER BY rowid DESC",
            conn
        )

        st.dataframe(
            feedback_df,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Registered Users")

        users_df = pd.read_sql_query(
            "SELECT id, username FROM users ORDER BY id DESC",
            conn
        )

        st.dataframe(
            users_df,
            use_container_width=True,
            hide_index=True
        )

        conn.close()
