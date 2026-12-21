#include "shell/presentation.hpp"
#include <iostream>

int main()
{
    using maple::Display;
    using maple::Presentation;
    using maple::presentationFor;

    int failures = 0;
    const auto check = [&](const char* scenario, Display display, Presentation expected) {
        const bool passed = presentationFor(display) == expected;
        std::cout << (passed ? "PASS " : "FAIL ") << scenario << '\n';
        if (!passed) {
            ++failures;
        }
    };

    const Display phone{390, 844, true};
    check("phone before docking", phone, Presentation::mobile);
    check("external monitor", {1920, 1080, false}, Presentation::desktop);
    check("phone while docked", phone, Presentation::mobile);
    check("landscape phone", {844, 390, true}, Presentation::mobile);
    check("below tablet threshold", {599, 960, true}, Presentation::mobile);
    check("at tablet threshold", {960, 600, true}, Presentation::tablet);
    check("touchscreen laptop with override",
          {1440, 900, true, Presentation::desktop}, Presentation::desktop);
    check("manual mobile preview",
          {1280, 720, false, Presentation::mobile}, Presentation::mobile);
    check("tablet with no override", {800, 1280, true}, Presentation::tablet);
    return failures == 0 ? 0 : 1;
}
