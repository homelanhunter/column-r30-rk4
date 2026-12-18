// IBSimu v3 non-paraxial cross-check input loader skeleton
// Grid CSV: results/v3_ibsimu_axis_grid_mag_cal.csv (columns: z_mm, V_interp, Ez_interp, Bz_T)
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

struct AxisSample {
    double z_mm;
    double V;
    double Ez;
    double Bz_T;
};

int main() {
    const std::string path = "results/v3_ibsimu_axis_grid_mag_cal.csv";
    std::ifstream ifs(path);
    if (!ifs) {
        std::cerr << "Failed to open " << path << "\n";
        return 1;
    }
    std::string line;
    std::getline(ifs, line); // header
    std::vector<AxisSample> data;
    while (std::getline(ifs, line)) {
        if (line.empty()) continue;
        std::stringstream ss(line);
        std::string tok;
        AxisSample s{};
        if (!std::getline(ss, tok, ',')) continue; s.z_mm = std::stod(tok);
        if (!std::getline(ss, tok, ',')) continue; s.V = std::stod(tok);
        if (!std::getline(ss, tok, ',')) continue; s.Ez = std::stod(tok);
        if (!std::getline(ss, tok, ',')) continue; s.Bz_T = std::stod(tok);
        data.push_back(s);
    }
    std::cout << "Loaded IBSimu v3 axis samples: " << data.size() << "\n";
    // TODO: Map V/Ez/Bz onto IBSimu MeshScalarField / ParticleDataBase and trace 1, 3, 5 mrad.
    return 0;
}
