# Check in page for streamlit GUI

import streamlit as st
import mysql.connector
import checkIn
from connections import getConnection

st.set_page_config(page_title="Facility Check-In", layout="wide")

class displayStatus:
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

# checks in and out a user
def checkInUser(session: displayStatus):
    # reset the flags
    session.reset()

    try:
        input = st.session_state.user_input
        if not input.isdecimal():
            raise ValueError("Invalid user ID number")
        st.session_state.user_input = ""

        db = getConnection()
        cursor = db.cursor()
        # Check out user
        if checkIn.isCheckedIn(userID=input, cursor=cursor):
            name = checkIn.checkOut(userID=input, db=db)
            session.message = "Checked out " + name
            session.showOut = True
        # Check in user
        else:
            name = checkIn.checkIn(userID=input, db=db)
            session.message = "Checked in " + name
            session.showIn = True
            if checkIn.isUserBirthday(userID=input, db=db):
                session.showBirthday = True
                session.message = "Today is " + name + " birthday!"

    # User denied
    except Exception as e:
        session.message = "Error: " + str(e)
        session.showDenied = True

# checks out all logged in users
def checkOutAllUsers(session: displayStatus):
    # reset flags
    session.reset()

    try:
        checkIn.checkOutAllUsers(getConnection())
        session.message = "Successfully checked out all users."
        session.showOut = True
    except Exception as e:
        session.message = "Error: " + str(e)

# dialog box to confirm checking out all users
@st.dialog("Confirm check out")
def confirmCheckOutAll(s: displayStatus):
    st.write("Are you sure you want to check out **all** users?")
    yes, no = st.columns(2)
    if yes.button("Yes, check out all", type="primary", use_container_width=True):
        checkOutAllUsers(s)
        st.rerun()  # closes the dialog and refreshes the page
    if no.button("Cancel", use_container_width=True):
        st.rerun()

# preserves the state of session after a button is pressed
if "session" not in st.session_state:
    st.session_state.session = displayStatus()
session = st.session_state.session

# interface layout
st.title("Facility Check-In")

if session.message:
    st.info(session.message)

st.text_input(label="Enter a user'session ID number", key="user_input")

# Enter on the left, Check out on the right
left, spacer, right = st.columns([1, 4, 2])
left.button(label="Enter", on_click=checkInUser, args=(session,))
right.button(
    label="Check out all users",
    on_click=confirmCheckOutAll,
    args=(session,),
    use_container_width=True,
)

if session.showIn:
    st.badge(label="Checked in", color="green", icon="✅")
    if session.showBirthday:
        st.badge(label="Users Birthday!", color="yellow", icon="⭐️")

if session.showOut:
    st.badge(label="Checked out", color="blue", icon="✅")

if session.showDenied:
    st.badge(label="Denied", color="red", icon="❌")
