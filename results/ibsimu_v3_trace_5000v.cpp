// IBSimu v3 5000 V trace check skeleton (placeholder Bz_T; formal sign-off frozen)
#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
#include <ibsimu.hpp>
#include <meshscalarfield.hpp>
#include <particledatabase.hpp>
#include <particles.hpp>
#include <epot_field.hpp>
#include <epot_efield.hpp>

struct GridRow {
    double z_mm, V, Ez, Bz_T;
};

static bool load_grid(const std::string& path, std::vector<GridRow>& out) {
    std::ifstream ifs(path);
    if (!ifs) return false;
    std::string line;
    std::getline(ifs, line);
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
    ibsimu.set_message_threshold(MSG_VERBOSE, 1);
    ibsimu.set_thread_count(4);

    const std::string csv_path = "results/v3_ibsimu_axis_grid_mag_cal.csv";
    std::vector<GridRow> grid;
    if (!load_grid(csv_path, grid)) {
        std::cerr << "ERROR: failed to load " << csv_path << "\n";
        return 1;
    }

    const double h = 0.001;
    const double z_min_m = grid.front().z_mm * 1e-3;
    const double z_max_m = grid.back().z_mm * 1e-3;
    const int size_z = static_cast<int>(std::llround((z_max_m - z_min_m) / h)) + 1;
    const int size_r = 32;

    MeshScalarField epot(MODE_CYL, Int3D(size_z, size_r, 1), Vec3D(z_min_m, 0.0, 0.0), h);
    double bz_min = grid.front().Bz_T, bz_max = grid.front().Bz_T;
    for (int i = 0; i < size_z; ++i) {
        const size_t idx = (i < static_cast<int>(grid.size())) ? static_cast<size_t>(i) : (grid.size() - 1);
        const double v = grid[idx].V;
        if (grid[idx].Bz_T < bz_min) bz_min = grid[idx].Bz_T;
        if (grid[idx].Bz_T > bz_max) bz_max = grid[idx].Bz_T;
        for (int j = 0; j < size_r; ++j) {
            epot(i, j, 0) = v;
        }
    }

    std::cout << "Loaded rows=" << grid.size()
              << ", z_range_mm=[" << grid.front().z_mm << ", " << grid.back().z_mm << "]\n";
    std::cout << "Bz_T range: [" << bz_min << ", " << bz_max << "] T (is_placeholder=true)\n";
    std::cout << "Prepared MODE_CYL epot (" << size_z << "," << size_r
              << ") for 5000V alphas=[1,3,5] mrad (ref z_focus~0.29m; 2500V ref~0.199m)\n";
    return 0;
}
