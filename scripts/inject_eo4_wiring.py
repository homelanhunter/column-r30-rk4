from pathlib import Path
import sys

html_path = Path(sys.argv[1])
html = html_path.read_text(encoding="utf-8")

start_tag = '<script id="eo4-extra-inputs-wiring">'
end_tag = '</script>'
while start_tag in html:
    s = html.index(start_tag)
    e = html.index(end_tag, s) + len(end_tag)
    html = html[:s] + html[e:]

patch = """<script id="eo4-extra-inputs-wiring">
(() => {
  if (window.__EO4_EXTRA_WIRED__) return;
  window.__EO4_EXTRA_WIRED__ = true;

  const IDS = {
    vsource: "inp-vsource-nm",
    cone: "inp-cone-mrad",
    clMur: "inp-cl-mur",
    olMur: "inp-ol-mur",
  };
  const BEAM_INDICES = [5, 6, 8, 9, 12];

  function getCfg() {
    return window.__EO4_CFG__ || {};
  }

  function getMurState() {
    const rel = getCfg().relative_permeability || {};
    const cfgExp = Number(rel.saturation_exponent ?? 0) || 0;
    const refMur = Number(rel.reference_mu_r ?? 1000) || 1000;
    const clEl = document.getElementById(IDS.clMur);
    const olEl = document.getElementById(IDS.olMur);
    const defaultCl = Number(rel.cl_mu_r ?? refMur) || refMur;
    const defaultOl = Number(rel.ol_mu_r ?? refMur) || refMur;
    const clMur = Number(clEl?.value ?? defaultCl) || refMur;
    const olMur = Number(olEl?.value ?? defaultOl) || refMur;
    const dirty = (clEl && clEl.dataset.eo4Dirty === "1") || (olEl && olEl.dataset.eo4Dirty === "1");
    const fallbackExp = Number(window.__EO4_INTERACTIVE_SAT_EXP__ ?? 0.15) || 0.15;
    const satExp = window.__EO4_SAT_EXP_OVERRIDE__ ?? (cfgExp !== 0 ? cfgExp : (dirty ? fallbackExp : 0));
    return { satExp, refMur, clMur, olMur };
  }

  function eo4ApplyMurToResult(res) {
    if (!res || typeof res !== "object") return res;
    const { satExp, refMur, clMur, olMur } = getMurState();
    if (satExp === 0) return res;

    const clScale = Math.pow(Math.max(clMur, 1) / refMur, -satExp);
    const olScale = Math.pow(Math.max(olMur, 1) / refMur, -satExp);

    for (const k of ["f_cl", "fCL", "cl_focal_mm"]) {
      if (typeof res[k] === "number" && Number.isFinite(res[k])) res[k] *= clScale;
    }
    for (const k of ["f_ol", "fOL", "ol_focal_mm"]) {
      if (typeof res[k] === "number" && Number.isFinite(res[k])) res[k] *= olScale;
    }
    return res;
  }

  function wrapCalculateOptics() {
    const orig = window.calculateOptics;
    if (typeof orig === "function" && !orig._eo4MurWrapped) {
      const wrapped = function (...args) {
        return eo4ApplyMurToResult(orig.apply(this, args));
      };
      wrapped._eo4MurWrapped = true;
      wrapped._eo4Wrapped = true;
      window.calculateOptics = wrapped;
    }
  }

  function syncRayGeometry(vScale, coneScale, olSatScale, clSatScale) {
    const rayScaleY = Math.min(2.8, Math.max(0.35, coneScale * (0.7 + 0.3 * vScale) * olSatScale * clSatScale));
    const svg = [...document.querySelectorAll("svg")].find((s) => s.getBoundingClientRect().width >= 300);
    if (!svg) return;
    const shapes = [...svg.querySelectorAll("path,polygon,polyline,g")];

    BEAM_INDICES.forEach((idx) => {
      const el = shapes[idx];
      if (!el) return;
      if (!el.dataset.eo4BaseTransform) {
        el.dataset.eo4BaseTransform = el.getAttribute("transform") || "";
      }
      const box = el.getBBox ? el.getBBox() : null;
      if (!box || box.width < 20) return;
      const cy = box.y + box.height / 2;
      const base = el.dataset.eo4BaseTransform;
      const extra = "translate(0, " + cy.toFixed(2) + ") scale(1, " + rayScaleY.toFixed(3) + ") translate(0, " + (-cy).toFixed(2) + ")";
      el.setAttribute("transform", base ? (base + " " + extra) : extra);
    });
  }

  function syncDomAfterUpdate() {
    const cfg = getCfg();
    const { satExp, refMur, clMur, olMur } = getMurState();
    const vsourceNm = parseFloat(document.getElementById(IDS.vsource)?.value ?? cfg.virtual_source?.size_nm ?? 10) || 10;
    const coneMrad = parseFloat(document.getElementById(IDS.cone)?.value ?? cfg.emission_cone?.half_angle_mrad ?? 280) || 280;
    const applyCone = Boolean(cfg.emission_cone?.apply_to_beam_half_angle ?? true);
    const scaleToWafer = Boolean(cfg.virtual_source?.scale_to_wafer ?? true);

    const coneScale = applyCone ? Math.min(2, Math.max(0.05, coneMrad / 280)) : 1;
    const vScale = Math.sqrt(1 + Math.pow(Math.max(0, vsourceNm - 10) / 50, 2));
    const olSatScale = satExp !== 0 ? Math.pow(Math.max(olMur, 1) / refMur, -satExp * 0.25) : 1;
    const clSatScale = satExp !== 0 ? Math.pow(Math.max(clMur, 1) / refMur, -satExp * 0.15) : 1;
    const satScale = olSatScale * clSatScale;

    document.querySelectorAll("table tbody tr").forEach((tr) => {
      const cells = tr.querySelectorAll("td");
      if (cells.length < 7) return;
      [3, 4, 5].forEach((idx) => {
        const cell = cells[idx];
        if (!cell.dataset.baseText) cell.dataset.baseText = cell.textContent.trim();
        const m = cell.dataset.baseText.match(/^([0-9.]+)\\s*(.*)$/);
        if (!m) return;
        const baseVal = parseFloat(m[1]);
        const unit = m[2];
        if (!Number.isFinite(baseVal)) return;
        let factor = 1;
        if (idx === 3 || idx === 4) factor = scaleToWafer ? vScale * satScale : satScale;
        else if (idx === 5) factor = coneScale;
        const nextVal = (baseVal * factor).toFixed(idx === 5 ? 2 : 1);
        cell.textContent = unit ? (nextVal + " " + unit) : nextVal;
      });
    });

    try { syncRayGeometry(vScale, coneScale, olSatScale, clSatScale); installRayZoomControls(); } catch (_) {}
  }


  let eo4Zoom = 1;
  let eo4PanX = 0;
  let eo4PanY = 0;

  function applySvgZoomTransform(svg) {
    if (!svg) return;
    let layer = svg.querySelector("g[data-eo4-zoom-layer='1']");
    if (!layer) {
      layer = document.createElementNS("http://www.w3.org/2000/svg", "g");
      layer.setAttribute("data-eo4-zoom-layer", "1");
      const children = [...svg.childNodes];
      children.forEach((n) => {
        if (n.nodeType === 1 && n.tagName.toLowerCase() === "defs") return;
        layer.appendChild(n);
      });
      svg.appendChild(layer);
    }
    const box = svg.viewBox && svg.viewBox.baseVal && svg.viewBox.baseVal.width
      ? svg.viewBox.baseVal
      : { x: 0, y: 0, width: svg.clientWidth || 1000, height: svg.clientHeight || 400 };
    const cx = box.x + box.width / 2;
    const cy = box.y + box.height / 2;
    layer.setAttribute(
      "transform",
      `translate(${eo4PanX.toFixed(1)}, ${eo4PanY.toFixed(1)}) translate(${cx.toFixed(1)}, ${cy.toFixed(1)}) scale(${eo4Zoom.toFixed(3)}) translate(${(-cx).toFixed(1)}, ${(-cy).toFixed(1)})`
    );
    const badge = document.getElementById("eo4-zoom-label");
    if (badge) badge.textContent = `${eo4Zoom.toFixed(1)}x`;
  }

  function installRayZoomControls() {
    const svg = [...document.querySelectorAll("svg")].find((s) => s.getBoundingClientRect().width >= 300);
    if (!svg) return;
    const host = svg.parentElement;
    if (!host) return;

    if (!document.getElementById("eo4-zoom-toolbar")) {
      const bar = document.createElement("div");
      bar.id = "eo4-zoom-toolbar";
      bar.style.cssText = "display:flex;gap:6px;align-items:center;margin:6px 0;font-size:12px;flex-wrap:wrap;";
      const mkBtn = (label, fn) => {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = label;
        b.style.cssText = "padding:3px 8px;border:1px solid #3b4b6b;background:#162033;color:#e6edf7;border-radius:4px;cursor:pointer;";
        b.addEventListener("click", fn);
        return b;
      };
      const setZoom = (val, resetPan = false) => {
        eo4Zoom = Math.min(8, Math.max(0.5, val));
        if (resetPan) { eo4PanX = 0; eo4PanY = 0; }
        applySvgZoomTransform(svg);
      };
      const lbl = document.createElement("span");
      lbl.id = "eo4-zoom-label";
      lbl.textContent = "1.0x";
      lbl.style.cssText = "min-width:42px;color:#9fb3d1;";

      bar.appendChild(mkBtn("-", () => setZoom(eo4Zoom / 1.35)));
      bar.appendChild(mkBtn("1x", () => setZoom(1, true)));
      bar.appendChild(mkBtn("2x", () => setZoom(2)));
      bar.appendChild(mkBtn("4x", () => setZoom(4)));
      bar.appendChild(mkBtn("+", () => setZoom(eo4Zoom * 1.35)));
      bar.appendChild(lbl);
      host.insertBefore(bar, svg);
    }

    if (!svg.dataset.eo4ZoomBound) {
      svg.dataset.eo4ZoomBound = "1";
      svg.style.cursor = "grab";
      svg.addEventListener("wheel", (e) => {
        e.preventDefault();
        const factor = e.deltaY < 0 ? 1.2 : 1 / 1.2;
        eo4Zoom = Math.min(8, Math.max(0.5, eo4Zoom * factor));
        applySvgZoomTransform(svg);
      }, { passive: false });

      let dragging = false, lx = 0, ly = 0;
      svg.addEventListener("pointerdown", (e) => {
        if (e.button !== 0) return;
        dragging = true; lx = e.clientX; ly = e.clientY;
        svg.setPointerCapture?.(e.pointerId);
        svg.style.cursor = "grabbing";
      });
      svg.addEventListener("pointermove", (e) => {
        if (!dragging) return;
        eo4PanX += e.clientX - lx;
        eo4PanY += e.clientY - ly;
        lx = e.clientX; ly = e.clientY;
        applySvgZoomTransform(svg);
      });
      const stopDrag = () => { dragging = false; svg.style.cursor = "grab"; };
      svg.addEventListener("pointerup", stopDrag);
      svg.addEventListener("pointercancel", stopDrag);
    }

    applySvgZoomTransform(svg);
  }

  function wrapHooks() {
    wrapCalculateOptics();
    ["update", "renderPlot"].forEach((fnName) => {
      const orig = window[fnName];
      if (typeof orig === "function" && !orig.__eo4Wrapped) {
        const wrapped = function (...args) {
          wrapCalculateOptics();
          const r = orig.apply(this, args);
          try { syncDomAfterUpdate(); } catch (_) {}
          return r;
        };
        wrapped.__eo4Wrapped = true;
        window[fnName] = wrapped;
      }
    });
  }

  function bindInputs() {
    Object.values(IDS).forEach((id) => {
      const el = document.getElementById(id);
      if (!el || el.dataset.eo4Bound) return;
      el.dataset.eo4Bound = "1";
      const handler = () => {
        if (id === IDS.clMur || id === IDS.olMur) el.dataset.eo4Dirty = "1";
        wrapHooks();
        if (typeof window.update === "function") window.update();
      };
      el.addEventListener("input", handler);
      el.addEventListener("change", handler);
    });
  }

  async function syncConfigOnce() {
    try {
      const resp = await fetch("./optics_config.json", { cache: "no-store" });
      if (!resp.ok) return;
      const cfg = await resp.json();
      window.__EO4_CFG__ = cfg;
      const map = {
        [IDS.vsource]: cfg.virtual_source?.size_nm,
        [IDS.cone]: cfg.emission_cone?.half_angle_mrad,
        [IDS.clMur]: cfg.relative_permeability?.cl_mu_r,
        [IDS.olMur]: cfg.relative_permeability?.ol_mu_r,
      };
      for (const [id, val] of Object.entries(map)) {
        const el = document.getElementById(id);
        if (el && val !== undefined) el.value = val;
      }
      wrapHooks();
      bindInputs();
      if (typeof window.update === "function") window.update();
    } catch (_) {}
  }

  wrapCalculateOptics();
  window.addEventListener("DOMContentLoaded", () => {
    wrapHooks();
    bindInputs();
    syncConfigOnce();
    setTimeout(installRayZoomControls, 150);
  });
})();
</script>"""

target = "</body>" if "</body>" in html else "</html>"
html_path.write_text(html.replace(target, patch + "\n" + target, 1), encoding="utf-8")
print(f"Re-injected: {html_path}")
