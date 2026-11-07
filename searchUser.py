from mysql.connector.connection import MySQLConnection

def searchUser(userID, db: MySQLConnection):
    # gets all tuples information of a particular user
    query = "SELECT * FROM Users "
    query += "WHERE user_id = " + str(userID) + ";"

    # commits query
    cursor = db.cursor()
    cursor.execute(query)

    # returns the users tuple with all information
    return cursor.fetchone()
