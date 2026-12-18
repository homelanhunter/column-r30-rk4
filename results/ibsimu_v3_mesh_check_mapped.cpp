// IBSimu v3 axisymmetric field-mapping & single-point check (5000 V, 1/3/5 mrad)
#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
#include <ibsimu.hpp>
#include <meshscalarfield.hpp>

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

int main(int argc, char** argv) {
    ibsimu.set_message_threshold(MSG_VERBOSE, 1);
    ibsimu.set_thread_count(4);

    const std::string csv_path = "results/v3_ibsimu_axis_grid_mag_cal.csv";
    std::vector<GridRow> grid;
    if (!load_grid(csv_path, grid)) {
        std::cerr << "ERROR: failed to load " << csv_path << "\n";
        return 1;
    }

    // MeshScalarField (MODE_CYL) sanity check: 1.0 mm uniform z spacing
    const double h = 0.001; // 1 mm in m
    const double z_min_m = grid.front().z_mm * 1e-3;
    const double z_max_m = grid.back().z_mm * 1e-3;
    const int size_z = static_cast<int>(std::llround((z_max_m - z_min_m) / h)) + 1;
    const int size_r = 32;

    MeshScalarField epot(MODE_CYL, Int3D(size_z, size_r, 1), Vec3D(z_min_m, 0.0, 0.0), h);
    for (int i = 0; i < size_z; ++i) {
        const size_t idx = (i < static_cast<int>(grid.size())) ? static_cast<size_t>(i) : (grid.size() - 1);
        const double v = grid[idx].V;
        for (int j = 0; j < size_r; ++j) {
            epot(i, j, 0) = v;
        }
    }

    std::cout << "Mapped MODE_CYL epot: size=(" << size_z << "," << size_r
              << "), z=[" << z_min_m << ", " << z_max_m << "] m, rows=" << grid.size() << "\n";
    double v_min = epot(0,0,0), v_max = epot(0,0,0);
    for (int i = 0; i < size_z; ++i) {
        double val = epot(i, 0, 0);
        if (val < v_min) v_min = val;
        if (val > v_max) v_max = val;
    }
    const int mid = size_z / 2;
    std::cout << "Sample V: epot(0,0,0)=" << epot(0, 0, 0)
              << ", epot(" << mid << ",0,0)=" << epot(mid, 0, 0)
              << ", epot(" << (size_z - 1) << ",0,0)=" << epot(size_z - 1, 0, 0)
              << ", min=" << v_min << ", max=" << v_max << "\n";
    
    // Finite-difference Ez audit against CSV Ez_T (mm -> m)
    double max_ez_diff = 0.0;
    for (int i = 0; i < size_z; ++i) {
        const size_t idx = (i < static_cast<int>(grid.size())) ? static_cast<size_t>(i) : (grid.size() - 1);
        const int i0 = (i > 0) ? (i - 1) : 0;
        const int i1 = (i + 1 < size_z) ? (i + 1) : (size_z - 1);
        const double dz = (i1 > i0) ? ((i1 - i0) * h) : h;
        const double ez_fd = -(epot(i1, 0, 0) - epot(i0, 0, 0)) / dz;
        const double diff = std::abs(ez_fd - grid[idx].Ez);
        if (diff > max_ez_diff) max_ez_diff = diff;
    }
    std::cout << "Ez FD max_abs_diff=" << max_ez_diff << " V/m\n";

    
    // Bz_T summary & placeholder guard (keep formal sign-off frozen)
    double bz_min = grid.front().Bz_T, bz_max = grid.front().Bz_T;
    for (const auto& r : grid) {
        if (r.Bz_T < bz_min) bz_min = r.Bz_T;
        if (r.Bz_T > bz_max) bz_max = r.Bz_T;
    }
    std::cout << "Bz_T range: [" << bz_min << ", " << bz_max << "] T (is_placeholder=true)\n";
    std::cout << "5000V reference check: z_focus_ref~0.29m, alphas=[1,3,5] mrad; 2500V ref~0.199m\n";

    
    // Placeholder reference check summary for 5000 V (1, 3, 5 mrad) and 2500 V
    const double energies_ev[2] = {5000.0, 2500.0};
    const double z_refs_m[2] = {0.29, 0.199};
    for (int k = 0; k < 2; ++k) {
        const double v_beam = energies_ev[k];
        const double bz_peak = bz_max;
        const double r_larmor_approx_m = std::sqrt(2.0 * 9.1093837e-31 * 1.602176634e-19 * v_beam)
                                       / (1.602176634e-19 * (bz_peak > 1e-12 ? bz_peak : 1e-12));
        std::cout << "Ref beam=" << v_beam << " V, z_ref=" << z_refs_m[k]
                  << " m, approx_r_larmor_at_peak_Bz=" << r_larmor_approx_m << " m\n";
    }

    std::cout << "Target check: V=5000V (ref ~0.29m), alphas=[1,3,5] mrad [PLACEHOLDER_BZ]\n";
    return 0;
}
