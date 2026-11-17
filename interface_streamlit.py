# Entry point for the streamlit GUI

import streamlit as st
import mysql.connector
import connections
from pathlib import Path
#
@st.cache_resource
def getConnection():
    path = Path("databaseConnection.txt")
    if path.exists():
        with open(path, "r") as f:
            lines = [line.strip() for line in f]
        tunnel = connections.connectSSH(Host=lines[0], Port=lines[1], Username=lines[2], Password=lines[3])
        tunnel.start()
        db = connections.connectDatabase(Host=lines[4], Port=tunnel.local_bind_port, User=lines[5], Password=lines[6], Database=lines[7])
        print("Connected to database on " + lines[0])
        return db
    else:
        print("'databaseConnection.txt' was not found!")

getConnection()
pg = st.navigation([st.Page("page_checkIn.py")])
pg.run()
