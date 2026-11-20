import streamlit as st

from connections import getConnection

st.set_page_config(page_title="Manage Users", layout="wide")

MAX_RESULTS = 100  # maximum number of users returned per search


def escape_like(value: str) -> str:
    """Escape LIKE wildcards so the user's input is matched literally."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_users(name_prefix: str):
    """Run: SELECT name, email FROM Users WHERE name LIKE '<name>%'"""
    connection = getConnection()
    cursor = None
    try:
        cursor = connection.cursor()
        # Parameterized query (prevents SQL injection). The trailing % is added
        # to the parameter value, not concatenated into the SQL string.
        cursor.execute(
            "SELECT name, email FROM Users WHERE name LIKE %s LIMIT %s",
            (escape_like(name_prefix) + "%", MAX_RESULTS),
        )
        return cursor.fetchall()
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def update_user(old_name: str, old_email: str, new_name: str, new_email: str):
    """Update one user, identified by their current name and email."""
    connection = getConnection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE Users SET name = %s, email = %s "
            "WHERE name = %s AND email = %s LIMIT 1",
            (new_name, new_email, old_name, old_email),
        )
        connection.commit()
        return cursor.rowcount
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


# Which user is currently being edited: (name, email) or None
if "editing" not in st.session_state:
    st.session_state.editing = None

# ---- Header row: title on the left, search box in the top-right corner ----
title_col, search_col = st.columns([3, 1])

with title_col:
    st.title("User Search")

with search_col:
    st.button("Add user", key="add_user")  # placeholder: no behavior yet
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

        for i, (name, email) in enumerate(users):
            with st.container(border=True):
                if st.session_state.editing == (name, email):
                    # ---- Edit mode ----
                    new_name = st.text_input("Name", value=name, key=f"name_{i}")
                    new_email = st.text_input("Email", value=email, key=f"email_{i}")
                    save_col, cancel_col, _ = st.columns([1, 1, 6])

                    if save_col.button("Save", key=f"save_{i}", type="primary"):
                        try:
                            updated = update_user(name, email, new_name.strip(), new_email.strip())
                            st.session_state.editing = None
                            if updated:
                                st.toast("User updated")
                            else:
                                st.toast("No rows were changed")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Could not update user: {e}")

                    if cancel_col.button("Cancel", key=f"cancel_{i}"):
                        st.session_state.editing = None
                        st.rerun()
                else:
                    # ---- Display mode: Name | Email | Edit (button flush right) ----
                    name_col, email_col, edit_col = st.columns([3, 5, 1], vertical_alignment="center")
                    name_col.subheader(name)
                    email_col.write(email)
                    if edit_col.button("Edit", key=f"edit_{i}", use_container_width=True):
                        st.session_state.editing = (name, email)
                        st.rerun()
    elif users is not None:
        st.info("No users found.")
else:
    st.write("Type a name in the box at the top right to search.")
