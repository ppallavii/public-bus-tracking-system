
import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
from streamlit_geolocation import streamlit_geolocation

st.set_page_config(
    page_title="Mysuru Bus Tracking System",
    page_icon="🚌",
    layout="wide"
)

# DRIVER ID AND BUS NUMBER MAPPING
# Change these sample IDs to your actual driver IDs.
DRIVER_TO_BUS = {
    "DRV101": "101",
    "DRV102": "102",
    "DRV103": "103",
    "DRV104": "104"
}

# DATABASE
conn = sqlite3.connect("bus.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS locations (
    bus TEXT PRIMARY KEY,
    driver_id TEXT,
    latitude REAL,
    longitude REAL,
    updated TEXT
)
""")
conn.commit()

# PAGE DESIGN
st.markdown("""
<style>
.stApp {
    background-color: white;
    color: #111111;
}
h1, h2, h3, p, label {
    color: #111111 !important;
}
.stButton button {
    background-color: #123c69;
    color: white;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

st.title("🚌 Mysuru Public Bus Tracking System")
st.write("Track buses in Mysuru using GPS.")
st.divider()

menu = st.sidebar.radio(
    "Main Menu",
    ["Home", "Driver GPS Tracking", "Passenger Live Tracking"]
)

# HOME
if menu == "Home":
    st.header("Welcome!")
    st.write("""
    This website allows bus drivers to share their GPS location
    and passengers to view the latest available bus location.
    """)
    st.info("Select Driver GPS Tracking or Passenger Live Tracking from the menu.")

# DRIVER GPS TRACKING
elif menu == "Driver GPS Tracking":

    st.header("Driver GPS Tracking")

    driver_id = st.text_input("Enter Your Driver ID")

    if driver_id:
        driver_id = driver_id.strip().upper()

    if driver_id in DRIVER_TO_BUS:

        bus_number = DRIVER_TO_BUS[driver_id]

        st.success("Driver ID verified!")
        st.write("Your Assigned Bus Number:", bus_number)

        st.write("Allow location permission when your browser asks.")

        # Read GPS from the driver's device
        location = streamlit_geolocation()

        if location and location.get("latitude") is not None:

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

                st.success("Your bus location has been shared with passengers!")

        else:
            st.warning("GPS location not detected. Allow location access and try again.")

    elif driver_id:
        st.error("Invalid Driver ID. Please check your ID.")

    else:
        st.info("Enter your Driver ID to continue.")

# PASSENGER TRACKING
elif menu == "Passenger Live Tracking":

    st.header("Passenger Live Bus Tracking")

    bus_number = st.text_input("Enter Bus Number")

    if st.button("Track Bus"):

        if bus_number.strip():

            result = cur.execute("""
                SELECT driver_id, latitude, longitude, updated
                FROM locations
                WHERE bus = ?
            """, (bus_number.strip(),)).fetchone()

            if result:

                driver_id, latitude, longitude, updated = result

                st.success("Bus location found!")

                st.write("Bus Number:", bus_number)
                st.write("Driver ID:", driver_id)
                st.write("Last Updated:", updated)

                map_data = pd.DataFrame({
                    "latitude": [latitude],
                    "longitude": [longitude]
                })

                st.subheader("Bus Location on Mysuru Map")
                st.map(map_data, zoom=13)

                st.caption(
                    "This map displays the latest location shared by the driver."
                )

            else:
                st.warning("No location shared by this bus driver yet.")

        else:
            st.error("Please enter a bus number.")

st.divider()
st.caption("Mysuru Public Bus Tracking System | Community Project")
