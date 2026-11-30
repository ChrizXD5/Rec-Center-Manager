from mysql.connector.connection import MySQLConnection
from datetime import date

# helper function
def _getName(userID, cursor):
    query = "SELECT name FROM Users WHERE user_id = " + userID + ";";
    cursor.execute(query)
    
    # attempts to get the name
    row = cursor.fetchone()
    return row[0]

# helper function
def _canCheckIn(userID, cursor):
    # check if user has valid membership
    query = """
        SELECT EXISTS (
            SELECT 1 FROM Users
            WHERE user_id = %s AND membership_end_date >= CURRENT_DATE()
        )
    """
    cursor.execute(query, (userID,))
    if not bool(cursor.fetchone()[0]):
        name = _getName(userID=userID, cursor=cursor)
        raise Exception(f"{name} membership is expired")

    # check if users waiver is signed
    query = """
        SELECT EXISTS (
            SELECT 1 FROM Users
            WHERE user_id = %s AND waiver_signed = TRUE
        )
    """
    cursor.execute(query, (userID,))
    if not bool(cursor.fetchone()[0]):
        name = _getName(userID=userID, cursor=cursor)    
        raise Exception(f"{name} wavier is not signed")

    return True

def isCheckedIn(userID, cursor):
    query = "SELECT * FROM CheckInLog WHERE user_id = " + userID + " AND checkout_time IS NULL"
    cursor.execute(query)
    row = cursor.fetchone()
    if row is None:
        return False
    else:
        return True

def isUserBirthday(userID, db: MySQLConnection):
    cursor = db.cursor()
    cursor.execute("SELECT birthday FROM Users WHERE user_id = %s", (userID,))
    row = cursor.fetchone()
    cursor.close()

    if row is None or row[0] is None:
        return False

    birthday = row[0]
    today = date.today()
    return (birthday.month, birthday.day) == (today.month, today.day)

def checkIn(userID, db: MySQLConnection):
    cursor = db.cursor()

    # check if user exists
    try:
        _getName(userID, cursor)
    except TypeError:
        raise ValueError("User was not found")

    # check if user is already checked in
    if isCheckedIn(userID, cursor) == True:
        raise ValueError("User is already checked in")

    # check if a user is eligible to check in
    # function throws an error if invalid
    _canCheckIn(userID=userID, cursor=cursor)

    # get the name and check in user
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
        if isCheckedIn(userID, cursor) == False:
            raise ValueError("User is not currently checked in")
    except:
        raise ValueError("User is not currently checked in")

    # check out the user
    name = _getName(userID, cursor)
    query = "UPDATE CheckInLog SET checkout_time = NOW() WHERE user_id = " + userID + " AND checkout_time IS NULL"
    cursor.execute(query)
    db.commit()
    return name

def checkOutAllUsers(db: MySQLConnection):
    cursor = db.cursor()

    query = """
            UPDATE CheckInLog
            SET checkout_time = NOW()
            WHERE checkout_time IS NULL;
            """

    cursor.execute(query)
    db.commit()
