# Check in page for streamlit GUI

import streamlit as st
import mysql.connector
from checkIn import checkIn
from checkIn import checkOut
from checkIn import isCheckedIn
from checkIn import isUserBirthday
from connections import getConnection

class badgeStatus:
    showIn = False
    showOut = False
    showDenied = False
    showBirthday = False
    message = ""

    def reset(self):
        self.showIn = False
        self.showOut = False
        self.showDenied = False
        self.showBirthday = False
        self.message = ""

# function checks in and out a user
def checkInUser(s: badgeStatus):
    # reset the flags
    s.reset()

    try:
        input = st.session_state.user_input
        if not input.isdecimal():
            raise ValueError("Invalid user ID number")
        st.session_state.user_input = ""

        db = getConnection()
        cursor = db.cursor()
        # Check out user
        if isCheckedIn(userID=input, cursor=cursor):
            name = checkOut(userID=input, db=db)
            st.write("Checked out " + name)
            s.showOut = True
        # Check in user
        else:
            name = checkIn(userID=input, db=db)
            st.write("Checked in " + name)
            s.showIn = True
            if isUserBirthday(userID=input, db=db):
                s.showBirthday = True
                s.message = "Today is " + name + " birthday!"

    # User denied
    except Exception as e:
        s.message = str(e)
        s.showDenied = True

# preserves the state of s after a button is pressed
if "s" not in st.session_state:
    st.session_state.s = badgeStatus()
s = st.session_state.s

# interface layout
st.title("Facility Check-In")

if s.message:
    st.subheader(body=s.message)

st.text_input(label="Enter a user's ID number", key="user_input")
st.button(label="Enter", on_click=checkInUser, args=(s,))

if s.showIn:
    st.badge(label="Checked in", color="green", icon="✅")
    if s.showBirthday:
        st.badge(label="Users Birthday!", color="yellow", icon="⭐️")

if s.showOut:
    st.badge(label="Checked out", color="blue", icon="✅")

if s.showDenied:
    st.badge(label="Denied", color="red", icon="❌")
