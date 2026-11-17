# Check in page for streamlit GUI

import streamlit as st
import mysql.connector
from checkIn import checkIn
from checkIn import checkOut
from checkIn import isCheckedIn
from connections import getConnection

# interface layout
st.title("Facility Check-In")

def checkInUser():
    try:
        input = st.session_state.user_input
        if not input.isdecimal():
            raise ValueError("Invalid user ID number")
        st.session_state.user_input = ""

        db = getConnection()
        cursor = db.cursor()
        if isCheckedIn(userID=input, cursor=cursor):
            name = checkOut(userID=input, db=db)
            st.write("Checked out " + name)
        else:
            name = checkIn(userID=input, db=db)
            st.write("Checked in " + name)
    except Exception as e:
        print(f"Error: {e}")

st.text_input(label="Enter a user's ID number", key="user_input")
st.button(label="Enter", on_click=checkInUser)
