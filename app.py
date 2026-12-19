
import streamlit as st
import sqlite3
import hashlib
from datetime import datetime

st.set_page_config(
    page_title="Mysuru Public Bus Tracking",
    page_icon="🚌",
    layout="wide"
)

# DATABASE
conn = sqlite3.connect("bus.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""CREATE TABLE IF NOT EXISTS buses(
    number TEXT PRIMARY KEY,
    start TEXT,
    destination TEXT,
    status TEXT
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS users(
    username TEXT PRIMARY KEY,
    password TEXT,
    role TEXT
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS delays(
    bus TEXT,
    reason TEXT,
    duration TEXT,
    date TEXT
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS feedback(
    name TEXT,
    bus TEXT,
    rating INTEGER,
    message TEXT
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS locations(
    bus TEXT,
    latitude REAL,
    longitude REAL,
    updated TEXT
)""")

cur.execute("SELECT COUNT(*) FROM buses")
if cur.fetchone()[0] == 0:
    sample = [
        ("101", "City Bus Stand", "Vijayanagar", "Running"),
        ("102", "City Bus Stand", "NIE College", "Running"),
        ("103", "Railway Station", "Devaraja Market", "Running"),
        ("104", "City Bus Stand", "Chamundi Hill", "Running")
    ]
    cur.executemany("INSERT INTO buses VALUES(?,?,?,?)", sample)

cur.execute("INSERT OR IGNORE INTO users VALUES(?,?,?)",
            ("admin", hashlib.sha256("admin123".encode()).hexdigest(), "admin"))
conn.commit()

def page_title():
    st.title("🚌 Public Bus Tracking System")
    st.caption("Smart Public Transportation | Mysuru, Karnataka")
    st.divider()

page_title()

menu = st.sidebar.radio(
    "Navigation",
    ["Home", "Search Bus", "Report Delay", "Feedback",
     "Register / Login", "Driver GPS", "Passenger Tracking",
     "Admin Dashboard"]
)

if menu == "Home":
    st.header("Welcome to Mysuru Public Bus Tracking System")
    st.write("Track buses, find routes and share feedback through one website.")

    a, b, c = st.columns(3)
    a.metric("Sample Buses", "4")
    b.metric("City", "Mysuru")
    c.metric("Platform", "Online")

    st.subheader("Our Features")
    st.write("""
    - Search for buses and routes
    - Driver location updates
    - Passenger bus tracking
    - Report bus delays
    - Submit passenger feedback
    - Admin bus management
    """)

    st.subheader("Popular Mysuru Places")
    st.write("""
    Mysore Palace | City Bus Stand | Railway Station |
    St. Philomena's Church | Mysuru Zoo |
    Chamundi Hill | Kukkarahalli Lake | Vijayanagar
    """)

elif menu == "Search Bus":
    st.header("🔎 Search Bus")
    buses = cur.execute("SELECT * FROM buses").fetchall()
    query = st.text_input("Enter bus number, starting point or destination")

    for bus in buses:
        if query.lower() in " ".join(bus).lower():
            st.subheader("Bus " + bus[0])
            st.write("From:", bus[1])
            st.write("To:", bus[2])
            st.write("Status:", bus[3])

            loc = cur.execute(
                "SELECT latitude, longitude, updated FROM locations WHERE bus=?",
                (bus[0],)
            ).fetchone()

            if loc:
                st.write("Last location updated:", loc[2])
                st.map([{"latitude": loc[0], "longitude": loc[1]}])
            else:
                st.info("No GPS location has been shared yet.")

elif menu == "Report Delay":
    st.header("Report Bus Delay")
    with st.form("delay"):
        bus = st.text_input("Bus number")
        duration = st.selectbox("Delay duration",
                                ["5-10 minutes", "10-20 minutes",
                                 "20-30 minutes", "More than 30 minutes"])
        reason = st.text_area("Reason for delay")
        submit = st.form_submit_button("Submit Report")

        if submit:
            cur.execute("INSERT INTO delays VALUES(?,?,?,?)",
                        (bus, reason, duration, str(datetime.now())))
            conn.commit()
            st.success("Delay report submitted successfully!")

elif menu == "Feedback":
    st.header("Passenger Feedback")
    with st.form("feedback"):
        name = st.text_input("Your name")
        bus = st.text_input("Bus number")
        rating = st.slider("Rating", 1, 5, 5)
        message = st.text_area("Your feedback")
        submit = st.form_submit_button("Submit Feedback")

        if submit:
            cur.execute("INSERT INTO feedback VALUES(?,?,?,?)",
                        (name, bus, rating, message))
            conn.commit()
            st.success("Thank you for your feedback!")

elif menu == "Register / Login":
    st.header("User Account")
    choice = st.radio("Choose", ["Register", "Login"])

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if choice == "Register":
        if st.button("Create Account"):
            try:
                hashed = hashlib.sha256(password.encode()).hexdigest()
                cur.execute("INSERT INTO users VALUES(?,?,?)",
                            (username, hashed, "user"))
                conn.commit()
                st.success("Account created!")
            except sqlite3.IntegrityError:
                st.error("Username already exists.")

    else:
        if st.button("Login"):
            hashed = hashlib.sha256(password.encode()).hexdigest()
            result = cur.execute(
                "SELECT role FROM users WHERE username=? AND password=?",
                (username, hashed)
            ).fetchone()
            if result:
                st.session_state.logged_in = username
                st.session_state.role = result[0]
                st.success("Login successful!")
            else:
                st.error("Invalid username or password.")

elif menu == "Driver GPS":
    st.header("Driver Location Update")
    st.info("Allow location access in your browser to share your position.")
    bus = st.text_input("Enter bus number")
    lat = st.number_input("Latitude", format="%.6f")
    lon = st.number_input("Longitude", format="%.6f")

    if st.button("Update Bus Location"):
        if bus:
            cur.execute(
                "INSERT INTO locations VALUES(?,?,?,?)",
                (bus, lat, lon, str(datetime.now()))
            )
            conn.commit()
            st.success("Location saved!")
        else:
            st.error("Enter a bus number.")

elif menu == "Passenger Tracking":
    st.header("Passenger Bus Tracking")
    bus = st.text_input("Enter bus number to track")

    if st.button("Find Bus"):
        loc = cur.execute(
            "SELECT latitude, longitude, updated FROM locations WHERE bus=? ORDER BY rowid DESC LIMIT 1",
            (bus,)
        ).fetchone()

        if loc:
            st.success("Bus location found!")
            st.write("Last updated:", loc[2])
            st.map([{"latitude": loc[0], "longitude": loc[1]}])
        else:
            st.warning("No location available for this bus yet.")

elif menu == "Admin Dashboard":
    st.header("Admin Dashboard")
    st.warning("Demo admin login: username admin | password admin123")

    username = st.text_input("Admin username")
    password = st.text_input("Admin password", type="password")

    if st.button("Open Dashboard"):
        hashed = hashlib.sha256(password.encode()).hexdigest()
        admin = cur.execute(
            "SELECT role FROM users WHERE username=? AND password=?",
            (username, hashed)
        ).fetchone()

        if admin and admin[0] == "admin":
            st.session_state.admin_access = True
        else:
            st.error("Admin login failed.")

    if st.session_state.get("admin_access"):
        st.subheader("Add Bus")
        with st.form("addbus"):
            number = st.text_input("Bus number")
            start = st.text_input("Starting point")
            destination = st.text_input("Destination")
            status = st.selectbox("Status", ["Running", "Delayed", "Not Running"])
            add = st.form_submit_button("Add Bus")

            if add:
                try:
                    cur.execute("INSERT INTO buses VALUES(?,?,?,?)",
                                (number, start, destination, status))
                    conn.commit()
                    st.success("Bus added!")
                except sqlite3.IntegrityError:
                    st.error("Bus already exists.")

        st.subheader("All Buses")
        st.dataframe(cur.execute("SELECT * FROM buses").fetchall())

        st.subheader("Delay Reports")
        st.dataframe(cur.execute("SELECT * FROM delays").fetchall())

        st.subheader("Passenger Feedback")
        st.dataframe(cur.execute("SELECT * FROM feedback").fetchall())

        st.subheader("Bus Locations")
        st.dataframe(cur.execute("SELECT * FROM locations").fetchall())

st.sidebar.divider()
st.sidebar.caption("Public Bus Tracking System | Mysuru")
