# Rec-Center-Manager
System to manage a recreational center using a MySQL database

## Setup

### Perquisites

1. MySQL server with a user Read and Write access to tables

2. Python version 3.10 or Newer

### Installation

1. Create a new database with the name of your choosing and run the schema.sql file found in at sql/schema.sql,
This creates all of the needed tables.

2. In the root of this repository run the following commands:
> python -m venv .venv

**Windows command prompt**
> .venv\Scripts\activate.bat

**macOS and Linux**
> source .venv/bin/activate

> pip install streamlit sshtunnel mysql-connector-python
