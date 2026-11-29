import streamlit as st
import mysql.connector
from pathlib import Path
from sshtunnel import SSHTunnelForwarder

def _connectDatabase(Host, Port, User, Password, Database):
    return mysql.connector.connect(
            host = Host,
            port = Port,
            user = User,
            password = Password,
            database = Database
        )

def _connectSSH(Host, Port, Username, Password):
    return SSHTunnelForwarder((Host, int(Port)),
                                ssh_username=Username,
                                ssh_password=Password,
                                # default loopback address and default MySQL port
                                remote_bind_address=('127.0.0.1', 3306))

# Caches a connection for 30 minutes (1800 seconds)
@st.cache_resource(ttl=1800)
def getConnection():
    path = Path("databaseConnection.txt")
    if path.exists():
        with open(path, "r") as f:
            lines = [line.strip() for line in f]
        # connect via SSH tunnel
        if lines[0] == "ssh" or lines[0] == "SSH":
            try:
                tunnel = _connectSSH(Host=lines[1], Port=lines[2], Username=lines[3], Password=lines[4])
                tunnel.start()
            except Exception:
                raise RuntimeError("Unable to establish a SSH Connection")

            try:
                db = _connectDatabase(Host=lines[5], Port=tunnel.local_bind_port, User=lines[6], Password=lines[7], Database=lines[8])
            except Exception:
                raise RuntimeError("Unable to connect to database")

        # connect directly to the database
        else:
            try:
                db = _connectDatabase(Host=lines[1], Port=lines[2], User=lines[3], Password=lines[4], Database=lines[5])
            except Exception:
                raise RuntimeError("Unable to connect to database")

        print("Connected to database on " + lines[1])
        return db
    else:
        print("'databaseConnection.txt' was not found!")
