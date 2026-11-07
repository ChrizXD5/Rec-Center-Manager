import os
import mysql.connector
from checkIn import checkIn
from checkIn import checkOut
from addEquipment import addEquipment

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
    print("3) Add equipment")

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

            case '2':
                print("Enter user's ID #: ", end="")
                userInput = input()
                clearScreen()

                name = checkOut(userInput, db)
                message = "successfully checked out " + name
                print(message)

            case '3':
                print("Enter the equipments name: ", end="")
                equipmentName = input()
                clearScreen()

                print("Enter the equipments type: ", end="")
                equipmentType = input()
                clearScreen()

                print("Enter the rentable length: ", end="")
                rentLength = input()
                clearScreen()

                addEquipment(equipmentName, equipmentType, rentLength, db)

            case _:
                print("Invalid option!")

    except Exception as e:
        print(f"Error: {e}")
