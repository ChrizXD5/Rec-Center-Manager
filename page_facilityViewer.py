import streamlit as st
import pandas as pd
from connections import getConnection

st.set_page_config(page_title='Equipment',layout='wide')
st.title("Facility Viewer")

searchTime = st.datetime_input(label="Search Time", value="now", width=200)

query = f"""SELECT 
    u.user_id,
    u.name,
    c.checkin_time,
    c.checkout_time
FROM Users u
JOIN CheckInLog c ON u.user_id = c.user_id
WHERE c.checkin_time <= '{searchTime}'
  AND (c.checkout_time >= '{searchTime}' OR c.checkout_time IS NULL);"""

if searchTime:
    conn = getConnection()
    cursor = conn.cursor()
    cursor.execute(query)
    rows = cursor.fetchall()
    columns = cursor.column_names
    cursor.close()
    conn.rollback()

    if not rows:
        st.info("No users were checked in at that time.")
    else:
        st.write(f"{len(rows)} result(s)")

        # --- Pandas table (added) ---
        df = pd.DataFrame(
            [
                (
                    user_id,
                    name,
                    str(checkin_time),
                    str(checkout_time) if checkout_time is not None else "Still checked in",
                )
                for user_id, name, checkin_time, checkout_time in rows
            ],
            columns=["User ID", "Name", "Check in time", "Check out time"],
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.divider()

        # --- Row-by-row output (unchanged from here down) ---
        headers = ["User ID", "Name", "Check in time", "Check out time"]
     
