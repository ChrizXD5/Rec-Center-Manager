import mysql.connector
import csv
import getpass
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

# clears the screen
def clearScreen():
    print("\033[H\033[J", end="")

# gets input and clears the screen before and after
def clearInput(message: str, protected = False):

    clearScreen()
    if protected:
        userInput = getpass.getpass(message, echo_char="*")
    else:
       userInput = input(message)

    clearScreen()
    return userInput

# Entry Point

if input("Connect to database over SSH? (y/N): ") == "y":
    
    tunnel = connectSSH(Host=clearInput("Enter hostname/ip address: "),
                        Port=clearInput("Enter SSH port number: "), 
                        Username=clearInput("Enter SSH username: "), 
                        Password=clearInput("Enter SSH password: ", protected=True))
    tunnel.start()
    
    db = connectDatabase(Host='127.0.0.1', 
                        User=clearInput("Enter database username: "),
                        Port=tunnel.local_bind_port,
                        Password=clearInput("Enter database password: ", protected=True),
                        Database=clearInput("Enter the name of the database: "))

else:
    db = connectDatabase(Host=clearInput("Enter database hostname/ip address: "),
                        Port=clearInput("Enter port number: "),
                        User=clearInput("Enter database username: "),
                        Password=clearInput("Enter database password", protected=True),
                        Database=clearInput("Enter the name of the database: "))

tableName = clearInput("Enter table name: ")
fileName = clearInput("Enter csv file name: ")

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
