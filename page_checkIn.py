# Check in page for streamlit GUI

import streamlit as st
import mysql.connector

# interface layout
st.title("Facility Check-In")

def checkInUser():
    try:
        if not st.session_state.user_input.isdecimal():
            raise ValueError("Invalid user ID number")
        st.write(st.session_state.user_input)
        st.session_state.user_input = ""
    except Exception as e:
        print(f"Error: {e}")

st.text_input(label="Enter a user's ID number", key="user_input")
st.button(label="Enter", on_click=checkInUser)
