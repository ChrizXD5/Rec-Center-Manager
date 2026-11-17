import getpass
import mysql.connector
from checkIn import checkIn
from checkIn import checkOut
from checkIn import isUserBirthday
from addEquipment import addEquipment
from addSpace import addSpace
from searchUser import searchUser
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

clearScreen()

# Main Menu
while True:
    print("Rec Center Manager")
    print("==================")
    print("OPTIONS")
    print("1) Check in user")
    print("2) Check out user")
    print("3) Add equipment")
    print("4) Add space")
    print("5) Search user")

    print("> ", end="")
    userInput = input()
    clearScreen()

    try:
        match userInput:
            case '1':
                print("Enter user's ID #: ", end="")
                userInput = input()
                clearScreen()

                name = checkIn(userInput, db)
                message = "successfully checked in " + name
                print(message)
                if (isUserBirthday(userID=userInput, db=db)):
                    message = "Today is " + name + " birthday!"
                else:
                    message = "Today is not " + name + " birthday."
                print(message)

            case '2':
                print("Enter user's ID #: ", end="")
                userInput = input()
                clearScreen()

                name = checkOut(userInput, db)
                message = "successfully checked out " + name
                print(message)

            case '3':
                print("Enter the equipment's name: ", end="")
                equipmentName = input()
                clearScreen()

                print("Enter the equipment's type: ", end="")
                equipmentType = input()
                clearScreen()

                print("Enter the rentable length: ", end="")
                rentLength = input()
                clearScreen()

                addEquipment(equipmentName, equipmentType, rentLength, db)

            case '4':
                print("Enter the space's name: ", end="")
                spaceName = input()
                clearScreen()

                print("Enter the space's type: ", end="")
                spaceType = input()
                clearScreen()

                addSpace(spaceName, spaceType, db)

            case '5':
                print("Enter the userID: ", end="")
                userID = input()
                clearScreen()

                print(searchUser(userID, db))

            case _:
                print("Invalid option!")

    except Exception as e:
        print(f"Error: {e}")
