import pathlib, re

p = pathlib.Path("eo4_spot_check_dashboard.html")
s = p.read_text(encoding="utf-8")

idx_cl = s.find('id="rng-cl"')
idx_ol = s.find('id="rng-ol"')
assert idx_cl != -1 and idx_ol != -1, "找不到 rng-cl 或 rng-ol"

start = s.rfind('<div class="ctrl-group"', 0, idx_cl)
end_ol_div = s.find('</div>', idx_ol)
end = s.find('</div>', end_ol_div + 1) + len('</div>')
assert start != -1 and end > start, "無法定位 CL/OL 區塊邊界"

new_coils = """<div class="coil-box" style="background:#090d16;border:1px solid #1e293b;border-radius:8px;padding:10px 12px;display:flex;flex-direction:column;gap:8px;">
  <div class="coil-title" style="font-size:12px;font-weight:700;color:#818cf8;display:flex;justify-content:space-between;"><span>CL 雙層線圈</span><span id="lbl-cl-total">626.2 A·t</span></div>
  <div class="ctrl-group">
    <div class="ctrl-lbl"><span>CL 主線圈 (534T)</span><span class="ctrl-val" id="lbl-cl1">0.976 A</span></div>
    <input type="range" id="rng-cl1" min="0.000" max="2.000" step="0.001" value="0.976" oninput="update()">
  </div>
  <div class="ctrl-group">
    <div class="ctrl-lbl"><span>CL 副線圈 (105T)</span><span class="ctrl-val" id="lbl-cl2">1.000 A</span></div>
    <input type="range" id="rng-cl2" min="0.000" max="2.500" step="0.001" value="1.000" oninput="update()">
  </div>
</div>
<div class="coil-box" style="background:#090d16;border:1px solid #1e293b;border-radius:8px;padding:10px 12px;display:flex;flex-direction:column;gap:8px;">
  <div class="coil-title" style="font-size:12px;font-weight:700;color:#818cf8;display:flex;justify-content:space-between;"><span>OL 雙層線圈</span><span id="lbl-ol-total">2251.9 A·t</span></div>
  <div class="ctrl-group">
    <div class="ctrl-lbl"><span>OL 主線圈 (2140T)</span><span class="ctrl-val" id="lbl-ol1">1.017 A</span></div>
    <input type="range" id="rng-ol1" min="0.500" max="1.600" step="0.001" value="1.017" oninput="update()">
  </div>
  <div class="ctrl-group">
    <div class="ctrl-lbl"><span>OL 副線圈 (101T)</span><span class="ctrl-val" id="lbl-ol2">0.750 A</span></div>
    <input type="range" id="rng-ol2" min="0.000" max="2.000" step="0.001" value="0.750" oninput="update()">
  </div>
</div>"""

s = s[:start] + new_coils + s[end:]

s = re.sub(r'(?:const|function)\s+currentToNiCL\s*=?\s*(?:\([^)]*\)|i)\s*=>?\s*[^;}\n]+[;}]?',
           'const currentToNiCL = (i1, i2) => 534.0 * i1 + 105.0 * i2;', s, count=1)
s = re.sub(r'(?:const|function)\s+currentToNiOL\s*=?\s*(?:\([^)]*\)|i)\s*=>?\s*[^;}\n]+[;}]?',
           'const currentToNiOL = (i1, i2) => 2140.0 * i1 + 101.0 * i2;', s, count=1)

s = re.sub(r'const\s+i_cl\s*=\s*\+?\s*document\.getElementById\("rng-cl"\)\.value\s*,\s*i_ol\s*=\s*\+?\s*document\.getElementById\("rng-ol"\)\.value\s*;',
           'const i_cl1=+document.getElementById("rng-cl1").value, i_cl2=+document.getElementById("rng-cl2").value, i_ol1=+document.getElementById("rng-ol1").value, i_ol2=+document.getElementById("rng-ol2").value;', s)
s = s.replace("currentToNiCL(i_cl), ol_ni=currentToNiOL(i_ol)", "currentToNiCL(i_cl1, i_cl2), ol_ni=currentToNiOL(i_ol1, i_ol2)")
s = s.replace('currentToNiCL(+document.getElementById("rng-cl").value)',
              'currentToNiCL(+document.getElementById("rng-cl1").value, +document.getElementById("rng-cl2").value)')

s = re.sub(
    r'(function autoFocus\(\)\s*\{)([\s\S]*?)(\n\s*\})',
    lambda m: m.group(1) + (
        m.group(2)
        .replace("currentToNiOL(m1)", "currentToNiOL(m1, +document.getElementById('rng-ol2').value)")
        .replace("currentToNiOL(m2)", "currentToNiOL(m2, +document.getElementById('rng-ol2').value)")
        .replace('getElementById("rng-ol").value', 'getElementById("rng-ol1").value')
    ) + m.group(3),
    s, count=1
)

p.write_text(s, encoding="utf-8")
print("PATCH_FILE_OK")
