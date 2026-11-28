import streamlit as st
import datetime

from connections import getConnection
from record_browser import read_connection

st.set_page_config(page_title="Manage Users", layout="wide")

MAX_RESULTS = 100  # maximum number of users returned per search

def escape_like(value: str) -> str:
    """Escape LIKE wildcards so the user's input is matched literally."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

@st.cache_data(ttl=300, show_spinner='Loading member names...')
def member_names():
    with read_connection() as db:
        cursor = db.cursor()
        try:
            cursor.execute('SELECT DISTINCT name FROM Users ORDER BY name')
            return [row[0] for row in cursor.fetchall()]
        finally:
            cursor.close()


def search_users(name_prefix: str):
    with read_connection() as db:
        cursor = db.cursor()
        try:
            cursor.execute('SELECT user_id, name, email FROM Users WHERE name LIKE %s ORDER BY name,user_id LIMIT %s',
                (escape_like(name_prefix)+'%', MAX_RESULTS))
            return cursor.fetchall()
        finally:
            cursor.close()

# Called when edit button is pressed
@st.dialog("Edit User")
def editUser(userID):
    # Chris's edit dialog, integrated with the local member search/profile UI.
    with read_connection() as db:
        cursor = db.cursor()
        try:
            cursor.execute(
                """SELECT name, email, birthday, membership_end_date, waiver_signed, admin_notes
                   FROM Users WHERE user_id = %s""", (userID,))
            row = cursor.fetchone()
        finally:
            cursor.close()
    if row is None:
        st.error("User not found.")
        return
    currentName, currentEmail, currentBirthday, currentEndDate, currentWaiver, currentNotes = row
    col1, col2 = st.columns(2)
    name = col1.text_input(label="Full name", value=currentName)
    email = col2.text_input(label="Email address", value=currentEmail)
    birthday = col1.date_input(label="Birthday", value=currentBirthday,
        min_value=datetime.date(1900, 1, 1), max_value=datetime.date.today())
    endDate = col2.date_input(label="Membership end date", value=currentEndDate)
    adminNotes = col1.text_input(label="Admin notes", value=currentNotes or "")
    col2.space("small")
    waiverSigned = col2.toggle("Waiver is signed", value=bool(currentWaiver))
    if col1.button(label="Save Changes"):
        validInput = True
        for value, message in [(name.strip(), 'Name is missing'),
                               (email.strip(), 'Email is missing'),
                               (birthday, 'Birthday is missing'),
                               (endDate, 'Membership end date is missing')]:
            if not value:
                st.write(message)
                validInput = False
        if validInput:
            db = getConnection()
            cursor = db.cursor()
            try:
                cursor.execute(
                    """UPDATE Users SET name=%s, email=%s, birthday=%s,
                    membership_end_date=%s, waiver_signed=%s, admin_notes=%s
                    WHERE user_id=%s""",
                    (name.strip(), email.strip(), birthday, endDate,
                     int(waiverSigned), adminNotes, userID))
                db.commit()
            except Exception:
                db.rollback()
                st.error('Changes could not be saved. Check the email and membership dates, then try again.')
                return
            finally:
                cursor.close()
            member_names.clear()
            st.toast(f"Updated {name}'s information")
            st.rerun()
    col2.space(1)
    if col2.button(label="Delete user", type="primary"):
        st.session_state["pending_delete"] = (userID, currentName)
        st.rerun()

@st.dialog("Delete User")
def confirmDeleteUser(userID, userName):
    st.warning(f"Are you sure you want to delete **{userName}**? This cannot be undone.")
    col1, col2 = st.columns(2)
    if col1.button("Yes, delete user", type="primary"):
        db = getConnection()
        cursor = db.cursor()
        try:
            cursor.execute("DELETE FROM Users WHERE user_id = %s", (userID,))
            db.commit()
        except Exception:
            db.rollback()
            st.error("The user could not be deleted. They may still have related records.")
            return
        finally:
            cursor.close()
        member_names.clear()
        st.toast(f"Deleted {userName}'s account")
        st.rerun()
    if col2.button("Cancel"):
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
            cursor.close()
            member_names.clear()
            st.toast(f"Created {name}'s account")
            st.rerun()

# Open the delete confirmation (set by the Edit dialog's Delete button)
pending_delete = st.session_state.pop("pending_delete", None)
if pending_delete is not None:
    confirmDeleteUser(*pending_delete)

# ---- Header row: title on the left, search box in the top-right corner ----
title_col, search_col = st.columns([3, 1])

with title_col:
    st.title("Manage Users")

with search_col:
    st.button("Add user", key="add_user", on_click=addUser)
    try:
        names = member_names()
    except Exception:
        names = []
        st.warning('Name suggestions are unavailable. You can still enter a search.')
    name_input = st.selectbox(
        'Name', names, index=None, accept_new_options=True,
        placeholder='Choose or type a name...', label_visibility='collapsed',
        key='view_member_name_search',
    ) or '' 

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
                email_col.page_link('page_members.py', label='View member', query_params={'member_id': str(user_id)})
                if edit_col.button("Edit", key=f"edit_{user_id}", use_container_width=True):
                    editUser(user_id)
    elif users is not None:
        st.info("No users found.")
else:
    st.write("Type a name in the box at the top right to search.")
