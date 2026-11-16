import os
import mysql.connector
from checkIn import checkIn
from checkIn import checkOut
from checkIn import isUserBirthday
from addEquipment import addEquipment
from addSpace import addSpace
from searchUser import searchUser

def createConnection(Host, User, Password, Database):
        database = mysql.connector.connect(
            host = Host,
            user = User,
            password = Password,
            database = Database
        )
        return database

def clearScreen():
    print("\033[H\033[J", end="")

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
                    message = "Today is not" + name + " birthday."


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
