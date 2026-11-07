import mysql.connector
import csv

def clearScreen():
    print("\033[H\033[J", end="")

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
clearScreen()
username = input("Enter username: ")
clearScreen()
userPassword = input("Enter password: ")
clearScreen()
databaseName = input("Enter database name: ")
clearScreen()
tableName = input("Enter table name: ")
clearScreen()
fileName = input("Enter fileName: ")
clearScreen()

# establishes a connection to mysql
db = createConnection(hostname, username, userPassword, databaseName)
cursor = db.cursor()

# gets the attributes from user
tableAttributes = []
attributeType = []
while True:
    print("Enter in the exact name of the table attribute ('quit' to end)")
    currentPrompt = "Attribute " + str(len(tableAttributes)) + ": "

    userInput = input(currentPrompt)
    if userInput == 'quit':
        break
    
    tableAttributes.append(userInput)
    clearScreen()
    while True:
        currentPrompt = "What is the type of " + userInput + ": "
        print(currentPrompt)
        print("1) 'string' char, varchar, date, timestamp, etc.")
        print("2) 'integer' integer, numeric, boolean, etc.")
        userInput = input(currentPrompt)
        if userInput == '1':
            attributeType.append("string")
            break
        if userInput == '2':
            attributeType.append("integer")
            break
        else:
            clearScreen()
            print("Please enter 1 or 2")
    clearScreen()

# make tab
attributes = "("
counter = 1
for x in tableAttributes:
    attributes += x
    if counter >= len(tableAttributes):
        attributes += ")"
    else:
        attributes += ", "
    counter += 1

placeholders = ", ".join(["%s"] * len(tableAttributes))
query = f"INSERT INTO {tableName} {attributes} VALUES ({placeholders})"

numberImported = 0
batch = []
with open(fileName, 'r', encoding='utf-8', newline='') as file:
    for lineNumber, row in enumerate(csv.reader(file), start=1):
        if not row:  # skip blank lines
            continue
        if len(row) != len(tableAttributes):
            print(f"Skipping line {lineNumber}: expected {len(tableAttributes)} fields, got {len(row)}")
            continue
        batch.append(row)
        if len(batch) >= 1000:
            cursor.executemany(query, batch)
            numberImported += len(batch)
            batch = []
            print(f"Imported: {numberImported}")

if batch:
    cursor.executemany(query, batch)
    numberImported += len(batch)
    print(f"Imported: {numberImported}")

db.commit()
cursor.close()
db.close()
