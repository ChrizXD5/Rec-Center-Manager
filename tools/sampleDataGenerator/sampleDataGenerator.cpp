#include <iostream>
#include <random>
#include <ctime>
#include <fstream>
#include "names.hpp"
#include <chrono>

#define delimiter ','
#define maxAge 87
#define currentYear 2026 
#define emailLength 8

struct membershipDates {
    std::string startDate;
    std::string endDate;
};

membershipDates genMemberDate() {
    int startYear = currentYear - (rand() % 7);
    int startMonth = (rand() % 12) + 1;
    int startDay;
    if (startMonth == 2)
        startDay = (rand() % 28) + 1;
    else
        startDay = (rand() % 30) + 1;

    int endYear, endMonth, endDay;
    while (true)
    {
        endYear = currentYear + ((rand() % 3) - 1);
        endMonth = (rand() % 12) + 1;
        if (endMonth == 2)
            endDay = (rand() % 27) + 1;
        else
            endDay = (rand() % 29) + 1;

        // make sure end date is later than start date
        if (startYear < endYear)
            break;
        else if (startYear == endYear) {
            if (startMonth < endMonth)
                break;
        }
            
    }

    membershipDates dates;
    dates.startDate = std::to_string(startYear) + '-' + std::to_string(startMonth) + '-' + std::to_string(startDay);
    dates.endDate = std::to_string(endYear) + '-' + std::to_string(endMonth) + '-' + std::to_string(endDay);

    return dates;
}

bool genWavier() {
    const int random = rand() % 100;

    if (random > 90)
        return false;
    
    return true;
}


std::string genBirthday() {
    int age = (rand() % maxAge) + 1;
    int year = currentYear - age;
    int month = (rand() % 12) + 1;
    int day;
    if (month == 2)
        day = (rand() % 28) + 1;
    else
        day = (rand() % 30) + 1;
    
    
    // convert birthday into string
    std::string birthday = "";
    birthday = std::to_string(year) + "-";
    birthday = birthday + std::to_string(month) + "-";
    birthday = birthday + std::to_string(day);
    
    return birthday;
}

std::string genEmail(int length) {
    std::string email = "";
    
    // list of characters to select from
    const std::string randomChars = "aqwertyuiopasdfghjklzxcvbnm12345678900";
    
    for (int i = 0; i < length; ++i)
    {
        email = email + randomChars[(rand() % 38)];
    }
    
    int random = rand() % 4;
    switch(random) {
        case 0:
        email = email + "@gmail.com";
        break;
        
        case 1:
        email = email + "@hotmail.com";
        break;
        
        case 2:
        email = email + "@outlook.com";
        break;
        
        case 3:
        email = email + "@uakron.edu";
        break;
    }
    
    return email;
}

std::string genName() {
    std::string firstName = names::firstNames[(rand() % 200)];
    std::string surName = names::surNames[(rand() % 200)];

    return firstName + " " + surName;
}

int main(int argc, char* argv[]) {
    auto startTime = std::chrono::steady_clock::now();
    
    unsigned int genAmount;
    try {
        std::size_t pos = 0;
        long long value = std::stoll(argv[1], &pos);

        if (pos != std::string(argv[1]).size()) {
            throw std::invalid_argument("trailing characters");
        }
        if (value <= 0 || value > std::numeric_limits<unsigned int>::max()) {
            throw std::out_of_range("not a positive unsigned int");
        }
        genAmount = static_cast<unsigned int>(value);
    }
    catch (const std::invalid_argument&) {
        std::cout << "Invalid input!\nPlease enter a positive number.\n";
        return 1;
    }
    catch (const std::out_of_range&) {
        std::cout << "Number out of range!\nPlease enter a positive number.\n";
        return 1;
    }

    srand(time(0));
    
    const long generationAmount = genAmount;
    std::ofstream output("output.csv");

    std::cout << "Generating " << generationAmount << " sample user(s)\n";
    output << "userID,name,email,DOB,startDate,endDate,wavierSigned\n";
    for (int i = 0; i < generationAmount; ++i) {
        // User ID number
        output << i << delimiter;

        output << genName() << delimiter;
        output << genEmail(emailLength) << delimiter;
        output << genBirthday() << delimiter;
        auto dates = genMemberDate();
        output << dates.startDate << delimiter;
        output << dates.endDate << delimiter;
        output << genWavier();

        output << '\n';
    }
    
    output.close();
    auto totalTime = std::chrono::steady_clock::now() - startTime;
    auto duration_ms = std::chrono::duration_cast<std::chrono::milliseconds>(totalTime).count();
    std::cout << "Done in " << duration_ms << " ms\n";

    return 0;
}
