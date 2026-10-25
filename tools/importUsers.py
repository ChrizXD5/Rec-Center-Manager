import mysql.connector
import csv

def createConnection(Host, User, Password, Database):
    database = mysql.connector.connect(
        host = Host,
        user = User,
        password = Password,
        database = Database
    )
    return database

# Gets database information from user
hostname = input("Enter hostname: ")
username = input("Enter username: ")
userPassword = input("Enter password: ")
databaseName = input("Enter database name: ")
tableName = input("Enter table name: ")
fileName = input("Enter fileName: ")

# establishes a connection to mysql
db = createConnection(hostname, username, userPassword, databaseName)
cursor = db.cursor()

numberImported = 0
# Open the CSV file in read ('r') text mode
with open(fileName, 'r', encoding='utf-8') as file:
    for line in file:
        line = line.strip()  # .strip() removes the trailing newline character
        currentData = 0
        buffer = ''
        userID = ''
        name = ''
        email = ''
        DOB = ''
        memStartDate = ''
        memEndDate = ''
        wavierSigned = ''

        # Gets values for each attribute for a tuple
        for char in line:
            if char == ',':
                match currentData:
                    case 0:
                        userID = buffer
                    case 1:
                        name = buffer
                    case 2:
                        email = buffer
                    case 3:
                        DOB = buffer
                    case 4:
                        memStartDate = buffer
                    case 5:
                        memEndDate = buffer
                currentData += 1
                buffer = ''

            else:
                buffer = buffer + char

                # special case for wavier
                if currentData == 6:
                    wavierSigned = buffer
        
        if wavierSigned == '':
            wavierSigned = '0'

        # ASSEMBLE THE QUERY!
        query = "INSERT INTO " + tableName + " (name, email, birthday, membership_start_date, membership_end_date, waiver_signed) VALUES ('" + name + "', '" + email + "', '" + DOB + "', '" + memStartDate + "', '" + memEndDate + "', " + wavierSigned + ");"

        # sends SQL statements to the database
        cursor.execute(query)

        numberImported += 1
        print(f"Imported: {numberImported}")

db.commit()
cursor.close()
db.close()
