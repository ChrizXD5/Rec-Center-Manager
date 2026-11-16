from mysql.connector.connection import MySQLConnection
from datetime import datetime

# helper function
def _getName(userID, cursor):
    query = "SELECT name FROM Users WHERE user_id = " + userID + ";";
    cursor.execute(query)
    
    # attempts to get the name
    row = cursor.fetchone()
    return row[0]

def _isCheckedIn(userID, cursor):
    query = "SELECT * FROM CheckInLog WHERE user_id = " + userID + " AND checkout_time IS NULL"
    cursor.execute(query)
    row = cursor.fetchone()
    if row is None:
        return False
    else:
        return True

def isUserBirthday(userID, db: MySQLConnection):
    cursor = db.cursor()
    query = "SELECT DATE(birthday, '%m-%d') FROM Users WHERE user_id = " + userID + ";"
    cursor.execute(query)
    row = cursor.fetchone()
    currentDate = datetime.now()

    if (row[0] == currentDate.strftime("%m-%d")):
        return True
    return False

def checkIn(userID, db: MySQLConnection):
    cursor = db.cursor()

    # check if user exists
    try:
        _getName(userID, cursor)
    except TypeError:
        raise ValueError("User was not found")

    # check if user is already checked in
    if _isCheckedIn(userID, cursor) == True:
        raise ValueError("User is already checked in")

    # attempts to get the name
    name = _getName(userID, cursor)
    query = "INSERT INTO CheckInLog (user_id, checkin_time) VALUES (" + userID + ", NOW());" 
    cursor.execute(query)
    db.commit()
    return name

# Inserts a time into a tuple with that has a NULL checkout_time
def checkOut(userID, db: MySQLConnection):
    cursor = db.cursor()

    # check if user is checked in and exists
    try:
        if _isCheckedIn(userID, cursor) == False:
            raise ValueError("User is not currently checked in")
    except:
        raise ValueError("User is not currently checked in")

    # check out the user
    name = _getName(userID, cursor)
    query = "UPDATE CheckInLog SET checkout_time = NOW() WHERE user_id = " + userID + " AND checkout_time IS NULL"
    cursor.execute(query)
    db.commit()
    return name
