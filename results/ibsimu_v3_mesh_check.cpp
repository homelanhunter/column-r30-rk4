// IBSimu v3 axisymmetric/2D mesh validation harness (draft)
// Input grid: results/v3_ibsimu_axis_grid_mag_cal.csv (296 pts, [-5.0, 290.0] mm)
// Targets: 2500 V (ref ~0.199 m), 5000 V (ref ~0.290 m), alphas = 1, 3, 5 mrad
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

struct GridRow {
    double z_mm, V, Ez, Bz_T;
};

static bool load_grid(const std::string& path, std::vector<GridRow>& out) {
    std::ifstream ifs(path);
    if (!ifs) return false;
    std::string line;
    std::getline(ifs, line); // header
    while (std::getline(ifs, line)) {
        if (line.empty()) continue;
        std::stringstream ss(line);
        std::string tok;
        GridRow r{};
        if (!std::getline(ss, tok, ',')) continue; r.z_mm = std::stod(tok);
        if (!std::getline(ss, tok, ',')) continue; r.V = std::stod(tok);
        if (!std::getline(ss, tok, ',')) continue; r.Ez = std::stod(tok);
        if (!std::getline(ss, tok, ',')) continue; r.Bz_T = std::stod(tok);
        out.push_back(r);
    }
    return !out.empty();
}

int main() {
    std::vector<GridRow> grid;
    const std::string csv_path = "results/v3_ibsimu_axis_grid_mag_cal.csv";
    if (!load_grid(csv_path, grid)) {
        std::cerr << "ERROR: failed to load " << csv_path << "\n";
        return 1;
    }
    std::cout << "Loaded rows=" << grid.size()
              << ", z_range_mm=[" << grid.front().z_mm << ", " << grid.back().z_mm << "]\n";

    // TODO (under MSYS2/MinGW + IBSimu):
    // 1. Build MeshScalarField (MODE_CYL, origo, size, h) and map V/Ez.
    // 2. Map Bz_T onto magnetic field / ParticleDataBase with sign check against v3_ez_sign_audit.json.
    // 3. Trace 2500 V & 5000 V at alpha = 1, 3, 5 mrad; export crossing_z, min_r_z, final_azimuth_deg.
    return 0;
}
