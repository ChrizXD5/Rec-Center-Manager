/*
    names.hpp

    Contains strings that hold most popular names
    given in the USA.
*/

#ifndef NAMES_HPP
#define NAMES_HPP

#include <string>

namespace names {

    // Top 100 boys' names + top 100 girls' names (1926-2025)
    // Source: https://www.ssa.gov/oact/babynames/decades/century.html
    extern const std::string firstNames[200];

    // Top 200 most common surnames in the US (US Census Bureau data)
    // Source: https://viborc.com/most-common-us-surnames-top-list/    
    const extern std::string surNames[200];
};

#endif
