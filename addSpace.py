from mysql.connector.connection import MySQLConnection

def addSpace(name, type, db: MySQLConnection):
    query = "INSERT INTO Spaces (space_name, space_type) VALUES ('"
    query += name + "','" + type + "');"

    # commits query
    cursor = db.cursor()
    cursor.execute(query)
    db.commit()
