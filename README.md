# Rec-Center-Manager
System to manage a recreational center using a MySQL database

## Setup

### Perquisites

1. MySQL server with a user account having Read and Write access to tables

2. Python version 3.14 or Newer

### Installation

1. Create a new database with the name of your choosing and run the schema.sql file found in at sql/schema.sql,
This creates all of the needed tables.

2. In the root of this repository run the following commands:
> python -m venv .venv

---

**Windows command prompt**
> .venv\Scripts\activate.bat

**macOS and Linux**
> source .venv/bin/activate

---

> pip install streamlit sshtunnel mysql-connector-python

> streamlit run interface_streamlit.py

### Establishing a connection

Now in order for the front end to come up you must create a file named **databaseConnection.txt**
and place into the root of this repository.

It is highly recommend to use a SSH tunnel partnered
with a localhost account on your MySQL server to not expose a direct
connection port to your database. But you may also use a direct connection
to the database over IP.

Note if you are running the streamlit interface on the same device as the MySQL server use the Connection over IP and use *localhost* as the MySQL server ip address

#### Connection over SSH

Inside of the **databaseConnection.txt** use the following example to format your file:

```
ssh
10.0.0.1   <SSH Ip address>
22         <SSH port number>
user       <SSH username>
password   <SSH password> 
127.0.0.1  <Loopback Interface>
user       <MySQL username> 
password   <MySQL password>  
reccenter  <Database name>
```

#### Connection over IP
Inside of the **databaseConnection.txt** use the following example to format your file:

```
ip
10.0.0.1   <MySQL server IP address>
3306       <MySQL port number>
user       <MySQL username>
password   <MySQL password> 
reccenter  <Database name>
```
