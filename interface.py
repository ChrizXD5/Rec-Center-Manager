import os
from checkIn import checkIn
from checkIn import checkOut

def createConnection(Host, User, Password, Database):
        database = mysql.connector.connect(
            host = Host,
            user = User,
            password = Password,
            database = Database
        )
        return database

def clearScreen():
    os.system('cls' if os.name == 'nt' else 'clear')


db = createConnection("localhost", "user", "2490", "reccenter")
clearScreen()

# Main Menu
while True:
    print("Rec Center Manager")
    print("==================")
    print("OPTIONS")
    print("1) Check in user")
    print("2) Check out user")

    userInput = input()
    match userInput:
        case 1:
            print("Enter user's ID #: ")
            userInput = input()
            name = checkIn(userInput, db)
            if name != False:
                message = "successfully checked in " + name 
        case 2:
            print("Enter user's ID #: ")
            userInput = input()
            checkOut(userInput, db)
            if name != False:
                message = "successfully checked out " + name 
        case _:
            print("Invalid option!")