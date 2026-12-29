// ENV-01 smoke probe: compiled and executed with VS 2022 17.14.47 / MSVC.
#include <iostream>

int main() {
    std::cout << "MSVC_OK _MSC_VER=" << _MSC_VER
              << " _MSC_FULL_VER=" << _MSC_FULL_VER
              << " _MSC_BUILD=" << _MSC_BUILD << "\n";
    return 0;
}
