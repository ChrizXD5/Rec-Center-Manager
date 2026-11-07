from mysql.connector.connection import MySQLConnection

def addEquipment(name, type, rentLength, db: MySQLConnection):
    query = "INSERT INTO Equipment (name, equipment_type, rentable_length_minutes) VALUES ('"
    query += name + "','" + type + "'," + str(rentLength) + ");"

    # commits query
    cursor = db.cursor()
    cursor.execute(query)
    db.commit()
