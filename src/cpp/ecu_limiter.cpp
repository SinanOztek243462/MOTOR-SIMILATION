#include <iostream>

// ECU (Engine Control Unit) Speed Limiter Simulator
// Returns bounded RPM based on max safe limits

extern "C" {
    double calculate_safe_rpm(double current_rpm, double requested_rpm) {
        double MAX_RPM = 600.0; // Over-speed threshold
        if (requested_rpm > MAX_RPM) {
            return MAX_RPM;
        }
        return requested_rpm;
    }
}

int main() {
    std::cout << "ECU Limiter initialized. Safe RPM limits enforced." << std::endl;
    return 0;
}
