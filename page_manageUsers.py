import streamlit as st
import datetime

from connections import getConnection

st.set_page_config(page_title="Manage Users", layout="wide")

MAX_RESULTS = 100  # maximum number of users returned per search

def escape_like(value: str) -> str:
    """Escape LIKE wildcards so the user's input is matched literally."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

def search_users(name_prefix: str):
    connection = getConnection()
    cursor = None
    try:
        cursor = connection.cursor()
        # Parameterized query (prevents SQL injection). The trailing % is added
        # to the parameter value, not concatenated into the SQL string.
        cursor.execute(
            "SELECT user_id, name, email FROM Users WHERE name LIKE %s LIMIT %s",
            (escape_like(name_prefix) + "%", MAX_RESULTS),
        )
        return cursor.fetchall()
    finally:
        if cursor is not None:
            cursor.close()

# Called when edit button is pressed
@st.dialog("Edit User")
def editUser(userID):

    db = getConnection()
    cursor = db.cursor()
    try:
        cursor.execute(
            """SELECT name, email, birthday, membership_end_date, waiver_signed, admin_notes
               FROM Users
               WHERE user_id = %s""",
            (userID,),
        )
        row = cursor.fetchone()
    finally:
        cursor.close()

    if row is None:
        st.error("User not found.")
        return

    # places user data from database into appropriate variable
    currentName, currentEmail, currentBirthday, currentEndDate, currentWaiver, currentNotes = row

    col1, col2 = st.columns(2)
    name = col1.text_input(label="Full name", value=currentName)
    email = col2.text_input(label="Email address", value=currentEmail)
    birthday = col1.date_input(
        label="Birthday",
        value=currentBirthday,
        min_value=datetime.date(1900, 1, 1),
        max_value=datetime.date.today(),
    )
    endDate = col2.date_input(label="Membership end date", value=currentEndDate)
    adminNotes = col1.text_input(label="Admin notes", value=currentNotes or "")
    col2.space("small")
    waiverSigned = col2.toggle("Waiver is signed", value=bool(currentWaiver))
    if col1.button(label="Save Changes", type="primary"):
        validInput = True
        if not name:
            st.write("Name is missing")
            validInput = False
        if not email:
            st.write("Email is missing")
            validInput = False
        if not birthday:
            st.write("Birthday is missing")
            validInput = False
        if not endDate:
            st.write("Membership end date is missing")
            validInput = False
        if validInput:
            birthday = birthday.strftime("%Y-%m-%d")
            endDate = endDate.strftime("%Y-%m-%d")
            waiverSigned = int(waiverSigned)

            query = f"""UPDATE Users 
                    SET name = '{name}', email = '{email}', birthday = '{birthday}', membership_end_date = '{endDate}', waiver_signed = {waiverSigned}, admin_notes = '{adminNotes}'
                    WHERE user_id = {userID};"""
            db = getConnection()
            cursor = db.cursor()
            cursor.execute(query)
            db.commit()

            st.toast(f"Updated {name}'s information")
            st.rerun()

@st.dialog("Add User")
def addUser():
    col1, col2 = st.columns(2)
    name = col1.text_input(label="Full name")
    email = col2.text_input(label="Email address")
    birthday = col1.date_input(
        label="Birthday",
        value=datetime.date(2000, 1, 1),   # what the picker starts on
        min_value=datetime.date(1900, 1, 1),
        max_value=datetime.date.today(),
    )
    endDate = col2.date_input(label="Membership end date", min_value="today")
    adminNotes = col1.text_input(label="Admin notes")
    col2.space("small")
    waiverSigned = col2.toggle("Waiver is signed")
    if col1.button(label="Create user", type="primary"):
        validInput = True
        if not name:
            st.write("Name is missing")
            validInput = False
        if not email:
            st.write("Email is missing")
            validInput = False
        if not birthday:
            st.write("Birthday is missing")
            validInput = False
        if not endDate:
            st.write("Membership end date is missing")
            validInput = False
        if validInput:
            birthday = birthday.strftime("%Y-%m-%d")
            endDate = endDate.strftime("%Y-%m-%d")
            waiverSigned = int(waiverSigned)

            query = f"""INSERT INTO Users (name, email, birthday, membership_start_date, membership_end_date, waiver_signed, admin_notes)
                    VALUES ('{name}', '{email}', '{birthday}', CURDATE(), '{endDate}', {waiverSigned}, '{adminNotes}');"""
            db = getConnection()
            cursor = db.cursor()
            cursor.execute(query)
            db.commit()
            st.toast(f"Created {name}'s account")
            st.rerun()

# ---- Header row: title on the left, search box in the top-right corner ----
title_col, search_col = st.columns([3, 1])

with title_col:
    st.title("Manage Users")

with search_col:
    st.button("Add user", key="add_user", on_click=addUser)
    name_input = st.text_input(
        "Name",
        placeholder="Search by name...",
        label_visibility="collapsed",
    )

st.divider()

# ---- Results: one full-width row per user ----
if name_input.strip():
    try:
        users = search_users(name_input.strip())
    except Exception as e:
        st.error(f"Database error: {e}")
        users = None

    if users:
        if len(users) >= MAX_RESULTS:
            st.caption(f"Showing the first {MAX_RESULTS} matches. Type more of the name to narrow the results.")
        else:
            st.caption(f"{len(users)} user(s) found")

        for user_id, name, email in users:
            with st.container(border=True):
                # Name | Email | Edit (button flush right)
                name_col, email_col, edit_col = st.columns([3, 5, 1], vertical_alignment="center")
                name_col.subheader(name)
                email_col.write(email)
                if edit_col.button("Edit", key=f"edit_{user_id}", use_container_width=True):
                    editUser(user_id)
    elif users is not None:
        st.info("No users found.")
else:
    st.write("Type a name in the box at the top right to search.")
