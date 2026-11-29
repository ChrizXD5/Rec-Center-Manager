# Entry point for the streamlit GUI

import streamlit as st
from connections import getConnection

# Preserve record filters when navigating to member details.
for key in list(st.session_state):
    if key.startswith('view_'):
        st.session_state[key] = st.session_state[key]

# test connection and cache it
try:
    getConnection()
    pg = st.navigation([
        st.Page("page_checkIn.py", title="Facility Check-In"),
        st.Page("page_facilityViewer.py", title="Facility Viewer"),
        st.Page("page_members.py", title="Manage Users", url_path="Members"),
        st.Page("page_equipment.py", title="Equipment", url_path="Equipment"),
        st.Page("page_spaces.py", title="Spaces & Reservations", url_path="Spaces"),
    ])
    pg.run()
except Exception as e:
    st.error("Error: " + str(e))
