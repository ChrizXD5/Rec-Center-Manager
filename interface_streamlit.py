# Entry point for the streamlit GUI

import streamlit as st
from connections import getConnection

# test connection and cache it
getConnection()
pg = st.navigation([st.Page("page_checkIn.py"), st.Page("page_manageUsers.py")])
pg.run()
