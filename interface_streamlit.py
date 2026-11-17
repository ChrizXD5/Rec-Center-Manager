# Entry point for the streamlit GUI

import streamlit as st

pg = st.navigation([st.Page("page_checkIn.py")])
pg.run()
