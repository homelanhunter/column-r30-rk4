// IBSimu v3 5000 V ParticleDataBaseCyl trace check (placeholder Bz_T; sign-off frozen)
#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
#include <ibsimu.hpp>
#include <geometry.hpp>
#include <meshscalarfield.hpp>
#include <epot_field.hpp>
#include <epot_efield.hpp>
#include <vectorfield.hpp>
#include <particledatabase.hpp>
#include <particles.hpp>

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


class AxisBzPlaceholderField : public VectorField {
public:
    AxisBzPlaceholderField(const std::vector<GridRow>& grid, double h)
        : grid_(grid), h_(h) {}
    virtual ~AxisBzPlaceholderField() {}
    virtual const Vec3D operator()(const Vec3D &x) const {
        if (grid_.empty()) return Vec3D(0.0, 0.0, 0.0);
        const double z_mm = x[0] * 1e3;
        const double z0 = grid_.front().z_mm;
        const double dz_mm = h_ * 1e3;
        int idx = static_cast<int>(std::llround((z_mm - z0) / dz_mm));
        if (idx < 0) idx = 0;
        if (idx >= static_cast<int>(grid_.size())) idx = static_cast<int>(grid_.size()) - 1;
        return Vec3D(0.0, 0.0, grid_[idx].Bz_T);
    }
private:
    const std::vector<GridRow>& grid_;
    double h_;
};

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

    Geometry geom(MODE_CYL, Int3D(size_z, size_r, 1), Vec3D(z_min_m, 0.0, 0.0), h);
    EpotField epot(geom);
    for (int i = 0; i < size_z; ++i) {
        const size_t idx = (i < static_cast<int>(grid.size())) ? static_cast<size_t>(i) : (grid.size() - 1);
        const double v = grid[idx].V;
        for (int j = 0; j < size_r; ++j) {
            epot(i, j, 0) = v;
        }
    }

    EpotEfield efield(epot);
    MeshScalarField scharge(MODE_CYL, Int3D(size_z, size_r, 1), Vec3D(z_min_m, 0.0, 0.0), h);
    for (int i = 0; i < size_z; ++i) {
        for (int j = 0; j < size_r; ++j) {
            scharge(i, j, 0) = 0.0;
        }
    }

    ParticleDataBaseCyl pdb(geom);
    const double m_e = 9.1093837e-31;
    const double q_e = -1.602176634e-19;
    const double v_beam = 5000.0;
    const double v_z = std::sqrt(2.0 * 1.602176634e-19 * v_beam / m_e);
    const double alphas_mrad[3] = {1.0, 3.0, 5.0};
    const double r0 = 0.002;

    for (double a_mrad : alphas_mrad) {
        const double alpha = a_mrad * 1e-3;
        const double vr = v_z * std::tan(alpha);
        pdb.add_particle(0.0, q_e, m_e, ParticlePCyl(0.0, 0.0, v_z, r0, vr, 0.0));
    }

    AxisBzPlaceholderField bfield(grid, h);
    std::cout << "DBG z_range=[" << z_min_m << "," << z_max_m << "] size_z=" << size_z << " grid_n=" << grid.size() << "\n"
              << "DBG V0=" << grid.front().V << " Vend=" << grid.back().V << " Bz_max=" << 0.00669434 << "\n"
              << "DBG efield(0,0,0)=(" << efield(Vec3D(0.0,0.0,0.0))[0] << "," << efield(Vec3D(0.0,0.0,0.0))[1] << "," << efield(Vec3D(0.0,0.0,0.0))[2] << ")\n";
    pdb.iterate_trajectories(scharge, efield, bfield);
    std::cout << "Cyl trace complete: 5000V alphas=[1,3,5] mrad, count=" << pdb.size()
              << " (is_placeholder_bz=true; ref z_focus~0.29m)\n";
    return 0;
}
