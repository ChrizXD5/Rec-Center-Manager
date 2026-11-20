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
# @st.cache_resource(ttl=1800)
def getConnection():
    path = Path("databaseConnection.txt")
    if path.exists():
        with open(path, "r") as f:
            lines = [line.strip() for line in f]
        tunnel = _connectSSH(Host=lines[0], Port=lines[1], Username=lines[2], Password=lines[3])
        tunnel.start()
        db = _connectDatabase(Host=lines[4], Port=tunnel.local_bind_port, User=lines[5], Password=lines[6], Database=lines[7])
        print("Connected to database on " + lines[0])
        return db
    else:
        print("'databaseConnection.txt' was not found!")
