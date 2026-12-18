// Auto-generated with split Physical groups for ElmerGrid (m, axisymmetric r-z)
SetFactory("OpenCASCADE");
Mesh.MshFileVersion = 2.2;
lc_domain = 0.0020;
lc_elec   = 0.0005;
eps = 1e-5;

vac_id = news; Rectangle(vac_id) = {0, -0.005000, 0, 0.035000, 0.295000, 0};
elec_ids[] = {};
// suppressor (-12.75 kV)
s_0 = news; Rectangle(s_0) = {0.000200, -0.000254, 0, 0.027800, 0.000120, 0};
elec_ids[0] = s_0;
// anode (0 kV)
s_1 = news; Rectangle(s_1) = {0.000200, 0.000850, 0, 0.027800, 0.000100, 0};
elec_ids[1] = s_1;
// CL_top (?止撮??CL))
s_2 = news; Rectangle(s_2) = {0.008000, 0.015860, 0, 0.020000, 0.001000, 0};
elec_ids[2] = s_2;
// CL_bot (?止撮??CL))
s_3 = news; Rectangle(s_3) = {0.005000, 0.017860, 0, 0.023000, 0.007000, 0};
elec_ids[3] = s_3;
// OL_outer (?止撮??OL))
s_4 = news; Rectangle(s_4) = {0.030000, 0.277160, 0, 0.002000, 0.003970, 0};
elec_ids[4] = s_4;
// OL_inner (?止撮??OL))
s_5 = news; Rectangle(s_5) = {0.006000, 0.278660, 0, 0.016000, 0.005000, 0};
elec_ids[5] = s_5;
// E_lens (-3~+3 kV)
s_6 = news; Rectangle(s_6) = {0.004000, 0.281910, 0, 0.012000, 0.001749, 0};
elec_ids[6] = s_6;

frag[] = BooleanFragments{ Surface{vac_id}; Delete; }{ Surface{elec_ids[]}; Delete; };
vac_surfs[] = {};
suppressor_surfs[] = Surface In BoundingBox{ 0.0002-eps, -0.000254-eps, -eps, 0.028+eps, -0.000134+eps, eps };
If (#suppressor_surfs[] > 0)
  Physical Surface("suppressor") = {suppressor_surfs[]};
EndIf
anode_surfs[] = Surface In BoundingBox{ 0.0002-eps, 0.00085-eps, -eps, 0.028+eps, 0.00095+eps, eps };
If (#anode_surfs[] > 0)
  Physical Surface("anode") = {anode_surfs[]};
EndIf
CL_top_surfs[] = Surface In BoundingBox{ 0.008-eps, 0.01586-eps, -eps, 0.028+eps, 0.01686+eps, eps };
If (#CL_top_surfs[] > 0)
  Physical Surface("CL_top") = {CL_top_surfs[]};
EndIf
CL_bot_surfs[] = Surface In BoundingBox{ 0.005-eps, 0.01786-eps, -eps, 0.028+eps, 0.02486+eps, eps };
If (#CL_bot_surfs[] > 0)
  Physical Surface("CL_bot") = {CL_bot_surfs[]};
EndIf
OL_outer_surfs[] = Surface In BoundingBox{ 0.03-eps, 0.27716-eps, -eps, 0.032+eps, 0.28113+eps, eps };
If (#OL_outer_surfs[] > 0)
  Physical Surface("OL_outer") = {OL_outer_surfs[]};
EndIf
OL_inner_surfs[] = Surface In BoundingBox{ 0.006-eps, 0.27866-eps, -eps, 0.022+eps, 0.28366+eps, eps };
If (#OL_inner_surfs[] > 0)
  Physical Surface("OL_inner") = {OL_inner_surfs[]};
EndIf
E_lens_surfs[] = Surface In BoundingBox{ 0.004-eps, 0.28191000000000005-eps, -eps, 0.016+eps, 0.28365900000000005+eps, eps };
If (#E_lens_surfs[] > 0)
  Physical Surface("E_lens") = {E_lens_surfs[]};
EndIf

// ?????芣?岳??vacuum??蹓????擗??嚚??湛謒???
used_surfs[] = {};
used_surfs[] += suppressor_surfs[];
used_surfs[] += anode_surfs[];
used_surfs[] += CL_top_surfs[];
used_surfs[] += CL_bot_surfs[];
used_surfs[] += OL_outer_surfs[];
used_surfs[] += OL_inner_surfs[];
used_surfs[] += E_lens_surfs[];
For k In {0:#frag[]-1}
  s = frag[k];
  already = 0;
  For j In {0:#used_surfs[]-1}
    If (used_surfs[j] == s)
      already = 1;
    EndIf
  EndFor
  If (already == 0)
    vac_surfs[] += s;
  EndIf
EndFor
Physical Surface("vacuum") = {vac_surfs[]};

// ????Ｘ?????ｇ??蹓暸??綜奕???迤???梯??叟■???
outer_bnd[] = Curve In BoundingBox{ 0.035-eps, -0.005-eps, -eps, 0.035+eps, 0.29+eps, eps };
axis_bnd[]  = Curve In BoundingBox{ -eps, -0.005-eps, -eps, eps, 0.29+eps, eps };
bot_cap_bnd[] = Curve In BoundingBox{ -eps, -0.005-eps, -eps, 0.035+eps, -0.005+eps, eps };
top_cap_bnd[] = Curve In BoundingBox{ -eps, 0.29-eps, -eps, 0.035+eps, 0.29+eps, eps };
Physical Curve("outer_boundary") = {outer_bnd[], bot_cap_bnd[], top_cap_bnd[]};
Physical Curve("axis_rz") = {axis_bnd[]};
suppressor_curves[] = Curve In BoundingBox{ 0.0002-eps, -0.000254-eps, -eps, 0.028+eps, -0.000134+eps, eps };
If (#suppressor_curves[] > 0)
  Physical Curve("suppressor_bnd") = {suppressor_curves[]};
EndIf
anode_curves[] = Curve In BoundingBox{ 0.0002-eps, 0.00085-eps, -eps, 0.028+eps, 0.00095+eps, eps };
If (#anode_curves[] > 0)
  Physical Curve("anode_bnd") = {anode_curves[]};
EndIf
CL_top_curves[] = Curve In BoundingBox{ 0.008-eps, 0.01586-eps, -eps, 0.028+eps, 0.01686+eps, eps };
If (#CL_top_curves[] > 0)
  Physical Curve("CL_top_bnd") = {CL_top_curves[]};
EndIf
CL_bot_curves[] = Curve In BoundingBox{ 0.005-eps, 0.01786-eps, -eps, 0.028+eps, 0.02486+eps, eps };
If (#CL_bot_curves[] > 0)
  Physical Curve("CL_bot_bnd") = {CL_bot_curves[]};
EndIf
OL_outer_curves[] = Curve In BoundingBox{ 0.03-eps, 0.27716-eps, -eps, 0.032+eps, 0.28113+eps, eps };
If (#OL_outer_curves[] > 0)
  Physical Curve("OL_outer_bnd") = {OL_outer_curves[]};
EndIf
OL_inner_curves[] = Curve In BoundingBox{ 0.006-eps, 0.27866-eps, -eps, 0.022+eps, 0.28366+eps, eps };
If (#OL_inner_curves[] > 0)
  Physical Curve("OL_inner_bnd") = {OL_inner_curves[]};
EndIf
E_lens_curves[] = Curve In BoundingBox{ 0.004-eps, 0.28191000000000005-eps, -eps, 0.016+eps, 0.28365900000000005+eps, eps };
If (#E_lens_curves[] > 0)
  Physical Curve("E_lens_bnd") = {E_lens_curves[]};
EndIf

MeshSize{ PointsOf{ Surface{frag[]}; } } = lc_elec;
Coherence;

// --- Localized mesh refinement (meters) ---
Mesh.MeshSizeExtendFromBoundary = 0;
Mesh.MeshSizeFromPoints = 0;
Mesh.MeshSizeFromCurvature = 0;

Field[1] = Box;
Field[1].VIn = 0.00025;      // Gun / Suppressor tip & bore (~0.25 mm)
Field[1].VOut = 0.005;       // Background (~5 mm)
Field[1].XMin = 0.0;         Field[1].XMax = 0.029;
Field[1].YMin = -0.001;      Field[1].YMax = 0.0015;

Field[2] = Box;
Field[2].VIn = 0.0008;       // CL rings (~0.8 mm)
Field[2].VOut = 0.005;
Field[2].XMin = 0.004;       Field[2].XMax = 0.029;
Field[2].YMin = 0.015;       Field[2].YMax = 0.0255;

Field[3] = Box;
Field[3].VIn = 0.0005;       // OL / E-lens bore & rings (~0.5 mm)
Field[3].VOut = 0.005;
Field[3].XMin = 0.0;         Field[3].XMax = 0.033;
Field[3].YMin = 0.276;       Field[3].YMax = 0.285;

Field[4] = Min;
Field[4].FieldsList = {1, 2, 3};
Background Field = 4;
