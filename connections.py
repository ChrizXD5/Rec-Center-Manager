import mysql.connector
from sshtunnel import SSHTunnelForwarder

def connectDatabase(Host, Port, User, Password, Database):
    return mysql.connector.connect(
            host = Host,
            port = Port,
            user = User,
            password = Password,
            database = Database
        )

def connectSSH(Host, Port, Username, Password):
    return SSHTunnelForwarder((Host, int(Port)),
                                ssh_username=Username,
                                ssh_password=Password,
                                # default loopback address and default MySQL port
                                remote_bind_address=('127.0.0.1', 3306))
