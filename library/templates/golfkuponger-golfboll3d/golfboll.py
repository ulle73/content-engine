"""Golfboll med Golfkuponger-tryck – headless Blender 5.2.

Bollen är i verklig storlek (diameter 42,67 mm). Dimplarna är riktig geometri.
Trycken (Titleist-skript + siffra från referensfotot, GK-loggan på sidan) ligger i
materialet och projiceras från bollens mitt, så de följer varje dimpel utan att
ändra formen – precis som tampongtryck under klarlacken på en riktig boll.

Kör:
  blender -b --factory-startup --python-exit-code 1 -P golfboll.py -- '<json>'
JSON-nycklar (alla valfria): se DEF nedan.
"""
import bpy, sys, json, math, os
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

DEF = {
    "out": os.path.join(REPO, "work", "golfboll3d", "out"),
    "res": 1600,
    "samples": 128,
    "subdiv": 10,                # 2,6 M hörn; 9 räcker för tester
    "dimples": 388,
    "titleist": True,            # Titleist-skriptet + siffran 1 på framsidan
    "gk_side": "side",           # "side" (90° från Titleist) eller "back" (180°)
    "gk_height": 0.95,           # loggans höjd i bollradier (0,95 ≈ 20 mm)
    "transparent": True,
    "shadow": True,
    "blend": None,               # sökväg för att spara .blend
    "render": True,
    # dimplar (assets/dimplar.json, tetraedriskt 388) och ljus – godkända värden 2026-12-03
    "radius_scale": 1.09, "depth_ratio": 0.14, "fillet": 0.15,
    "world": 0.35, "key": 4.0, "fill": 0.9, "top": 0.0, "rim": 0.6, "key_pos": [-0.12, -0.18, 0.30],
    "sss": 0.03, "exposure": 0.0, "view": "AgX", "look": "AgX - Medium High Contrast",
    "gk_color_srgb": [0.80, 0.64, 0.30],
    "angles": [  # namn, azimut (0 = Titleist-sidan, 90 = GK), elevation, brännvidd mm, (fyllnad 0.8), (bländare 22)
        ["01-fram", 0, 8, 100],
        ["02-tre-kvart", 45, 15, 100],
        ["03-gk-sida", 90, 8, 100],
        ["04-tre-kvart-bak", 135, 20, 100],
        ["05-bak", 180, 10, 100],
        ["06-andra-sidan", 270, 10, 100],
        ["07-topp", 20, 70, 100],
        ["08-underifran", 60, -25, 100],
        ["09-makro-gk", 90, 4, 180, 1.9, 32],
        ["10-makro-titleist", 0, 4, 180, 1.7, 32],
    ],
}
A = dict(DEF)
if "--" in sys.argv:
    A.update(json.loads(sys.argv[sys.argv.index("--") + 1]))

R = 0.042672 / 2  # bollradie i meter
ASSETS = os.path.join(HERE, "assets")

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------------------------------------------------------- dimpelmönster
def hemisphere_points(n, emin, iters=600):
    """n punkter jämnt fördelade på övre halvklotet, ingen under elevation emin."""
    zmin = math.sin(emin)
    i = np.arange(n) + 0.5
    z = 1 - (1 - zmin) * i / n
    phi = i * math.pi * (3 - math.sqrt(5))
    rr = np.sqrt(1 - z * z)
    P = np.c_[rr * np.cos(phi), rr * np.sin(phi), z]
    spacing = math.sqrt(2 * math.pi / n)
    for it in range(iters):
        D = P[:, None, :] - P[None, :, :]
        d2 = (D ** 2).sum(-1) + np.eye(n)
        F = (D / d2[..., None] ** 1.5).sum(1)
        F -= (F * P).sum(1, keepdims=True) * P
        lr = 0.06 * spacing * (1 - it / iters) + 0.004 * spacing
        P += lr * F / np.linalg.norm(F, axis=1, keepdims=True).mean()
        P /= np.linalg.norm(P, axis=1, keepdims=True)
        low = P[:, 2] < zmin
        if low.any():
            xy = P[low, :2]
            xy *= (math.sqrt(1 - zmin * zmin) / np.linalg.norm(xy, axis=1, keepdims=True))
            P[low, :2] = xy
            P[low, 2] = zmin
    return P


def dimple_layout(total):
    n = total // 2
    spacing = math.sqrt(2 * math.pi / n) * 0.93
    emin = spacing * 0.5 + 0.012
    up = hemisphere_points(n, emin)
    ring = (up[:, 2] < math.sin(emin) + 0.01).sum()
    th = math.pi / max(ring, 1)  # förskjut nedre halvan ett halvt steg -> sicksacksöm
    c, s = math.cos(th), math.sin(th)
    lo = up.copy()
    lo[:, 2] *= -1
    lo[:, 0], lo[:, 1] = c * up[:, 0] - s * up[:, 1], s * up[:, 0] + c * up[:, 1]
    C = np.vstack([up, lo])
    ang = np.arccos(np.clip(C @ C.T, -1, 1)) + np.eye(len(C)) * 9
    nn = ang.min(1)
    r = 0.47 * nn
    elev = np.abs(np.arcsin(np.clip(C[:, 2], -1, 1)))
    r = np.minimum(r, elev - 0.009)          # sömmen: ingen dimpel korsar ekvatorn
    depth = 0.15 * r                          # ~0,25 mm på en verklig boll
    return C.astype(np.float32), r.astype(np.float32), depth.astype(np.float32)


LAYOUT = A.get("layout", os.path.join(ASSETS, "dimplar.json"))
if LAYOUT and os.path.exists(LAYOUT):
    _L = json.load(open(LAYOUT))
    C = np.array(_L["centers"], dtype=np.float32)
    RAD = (np.array(_L["radius"]) * A.get("radius_scale", 1.0)).astype(np.float32)
    DEP = (A.get("depth_ratio", 0.12) * RAD).astype(np.float32)
else:
    C, RAD, DEP = dimple_layout(A["dimples"])
print(f"dimplar: {len(C)}  radie {RAD.min()*R*2000:.2f}-{RAD.max()*R*2000:.2f} mm diameter")

# ---------------------------------------------------------------- bollmesh
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=A["subdiv"], radius=1.0)
ball = bpy.context.active_object
ball.name = "Golfboll"
me = ball.data
nv = len(me.vertices)
V = np.empty(nv * 3, dtype=np.float32)
me.vertices.foreach_get("co", V)
V = V.reshape(-1, 3)
V /= np.linalg.norm(V, axis=1, keepdims=True)
disp = np.zeros(nv, dtype=np.float32)
for a in range(0, nv, 32768):
    b = min(a + 32768, nv)
    ang = np.arccos(np.clip(V[a:b] @ C.T, -1, 1))
    # sfärisk kalott (som en riktig dimpel) med en smal avrundning i kanten
    Rd = (RAD * RAD + DEP * DEP) / (2 * DEP)
    cap = np.sqrt(np.clip(Rd * Rd - ang * ang, 0, None)) - np.sqrt(Rd * Rd - RAD * RAD)
    t = np.clip((1 - ang / RAD) / A.get("fillet", 0.10), 0, 1)
    prof = np.clip(cap, 0, None) * t * t * (3 - 2 * t)
    disp[a:b] = prof.max(1)
V = V * (1 - disp)[:, None] * R
me.vertices.foreach_set("co", V.ravel())
me.update()
me.shade_smooth()
print(f"hörn: {nv}")

# ---------------------------------------------------------------- tryckmasker
# Maskerna görs av masker.py (kör den först om logga eller referens byts).
META = json.load(open(os.path.join(ASSETS, "tryck.json")))


def mask_image(name):
    img = bpy.data.images.load(os.path.join(ASSETS, name + ".png"))
    img.colorspace_settings.name = "Non-Color"
    return img


timg = mask_image("tryck_titleist")
gimg = mask_image("tryck_gk")
T = META["titleist"]; W, H, CX, CY, CR = T["W"], T["H"], T["cx"], T["cy"], T["r"]
aspect = META["gk"]["aspect"]
gold_srgb = np.array(A.get("gk_color_srgb", META["gk"]["gold_srgb"]))
gold_lin = np.where(gold_srgb <= 0.04045, gold_srgb / 12.92, ((gold_srgb + 0.055) / 1.055) ** 2.4)

# ---------------------------------------------------------------- material
mat = bpy.data.materials.new("Golfboll")
mat.use_nodes = True
nt = mat.node_tree
N, L = nt.nodes, nt.links
N.clear()
out = N.new("ShaderNodeOutputMaterial")
bsdf = N.new("ShaderNodeBsdfPrincipled")
L.new(bsdf.outputs[0], out.inputs["Surface"])

tc = N.new("ShaderNodeTexCoord")
nrm = N.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"
L.new(tc.outputs["Object"], nrm.inputs[0])
sep = N.new("ShaderNodeSeparateXYZ")
L.new(nrm.outputs[0], sep.inputs[0])


def madd(src, mul, add):
    m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY_ADD"
    L.new(src, m.inputs[0]); m.inputs[1].default_value = mul; m.inputs[2].default_value = add
    return m.outputs[0]


def gate(src, op, thr):
    m = N.new("ShaderNodeMath"); m.operation = op
    L.new(src, m.inputs[0]); m.inputs[1].default_value = thr
    return m.outputs[0]


def mul(a, b):
    m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"
    L.new(a, m.inputs[0]); L.new(b, m.inputs[1])
    return m.outputs[0]


def print_mask(img, u, v, g):
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(u, comb.inputs[0]); L.new(v, comb.inputs[1])
    tex = N.new("ShaderNodeTexImage"); tex.image = img
    tex.interpolation = "Cubic"; tex.extension = "CLIP"
    L.new(comb.outputs[0], tex.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHERSTEP"
    mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.65
    L.new(tex.outputs["Color"], mr.inputs["Value"])
    return mul(mr.outputs["Result"], g)


zero = N.new("ShaderNodeValue"); zero.outputs[0].default_value = 0.0
if A["titleist"]:
    tu = madd(sep.outputs["X"], CR / W, CX / W)
    tv = madd(sep.outputs["Z"], CR / H, 1 - CY / H)
    t_mask = print_mask(timg, tu, tv, gate(sep.outputs["Y"], "LESS_THAN", -0.3))
else:
    t_mask = zero.outputs[0]

hl = A["gk_height"]
wl = hl * aspect
if A["gk_side"] == "back":   # mitt på +Y, kameran tittar mot -Y: höger = -X
    gu = madd(sep.outputs["X"], -1 / wl, 0.5)
    gg = gate(sep.outputs["Y"], "GREATER_THAN", 0.3)
else:                         # mitt på +X, höger = +Y
    gu = madd(sep.outputs["Y"], 1 / wl, 0.5)
    gg = gate(sep.outputs["X"], "GREATER_THAN", 0.3)
gv = madd(sep.outputs["Z"], 1 / hl, 0.5)
g_mask = print_mask(gimg, gu, gv, gg)

white = (*A.get("white", [0.86, 0.865, 0.875]), 1)
mix1 = N.new("ShaderNodeMix"); mix1.data_type = "RGBA"
mix1.inputs["A"].default_value = white
mix1.inputs["B"].default_value = (0.012, 0.012, 0.014, 1)   # svart bläck
L.new(t_mask, mix1.inputs["Factor"])
mix2 = N.new("ShaderNodeMix"); mix2.data_type = "RGBA"
L.new(mix1.outputs["Result"], mix2.inputs["A"])
mix2.inputs["B"].default_value = (*[float(c) for c in gold_lin], 1)
L.new(g_mask, mix2.inputs["Factor"])
L.new(mix2.outputs["Result"], bsdf.inputs["Base Color"])

met = N.new("ShaderNodeMath"); met.operation = "MULTIPLY"
L.new(g_mask, met.inputs[0]); met.inputs[1].default_value = 0.9
L.new(met.outputs[0], bsdf.inputs["Metallic"])
rough = N.new("ShaderNodeMapRange")
L.new(g_mask, rough.inputs["Value"])
rough.inputs["To Min"].default_value = 0.38; rough.inputs["To Max"].default_value = 0.32
L.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
ssw = N.new("ShaderNodeMapRange")          # undervattenspridning bara i det vita skalet
L.new(g_mask, ssw.inputs["Value"])
ssw.inputs["To Min"].default_value = A.get("sss", 0.2); ssw.inputs["To Max"].default_value = 0.0
L.new(ssw.outputs["Result"], bsdf.inputs["Subsurface Weight"])
bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.9, 0.8)
bsdf.inputs["Subsurface Scale"].default_value = 0.0006
bsdf.inputs["Coat Weight"].default_value = 1.0       # klarlack över trycket
bsdf.inputs["Coat Roughness"].default_value = 0.09
bsdf.inputs["Coat IOR"].default_value = 1.5
# apelsinskal i lacken: mycket svag mikrostruktur
noise = N.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 6000.0
bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.00002
L.new(noise.outputs["Fac"], bump.inputs["Height"])
L.new(bump.outputs["Normal"], bsdf.inputs["Coat Normal"])
ball.data.materials.append(mat)

# ---------------------------------------------------------------- värld, ljus, kamera
world = bpy.data.worlds.new("Studio"); sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.78, 0.8, 0.83, 1)
bg.inputs["Strength"].default_value = A.get("world", 0.25)

rig = bpy.data.objects.new("LjusRigg", None); sc.collection.objects.link(rig)


def area(name, loc, size, power, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA"); ld.shape = "RECTANGLE"
    ld.size, ld.size_y = size
    ld.energy = power; ld.color = color
    ob = bpy.data.objects.new(name, ld); sc.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = (-ob.location).to_track_quat("-Z", "Y").to_euler()
    ob.parent = rig
    return ob


area("Key", tuple(A.get("key_pos", (-0.22, -0.20, 0.26))), (0.22, 0.30), A.get("key", 2.6))
area("Fill", (0.30, -0.12, 0.06), (0.30, 0.30), A.get("fill", 0.7), (0.95, 0.97, 1.0))
area("Rim", (0.10, 0.28, 0.18), (0.10, 0.40), A.get("rim", 1.8))
area("Topp", (0.0, 0.0, 0.40), (0.40, 0.40), A.get("top", 0.6))

floor = None
if A["shadow"]:
    bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0, 0, -R))
    floor = bpy.context.active_object; floor.name = "Skuggfangare"
    floor.is_shadow_catcher = True
    # bara skugga, inget studsljus: annars fyller planet dimplarnas skuggor och bollen blir platt
    floor.visible_diffuse = False
    floor.visible_glossy = False
    floor.visible_transmission = False

cam_d = bpy.data.cameras.new("Kamera"); cam = bpy.data.objects.new("Kamera", cam_d)
sc.collection.objects.link(cam); sc.camera = cam
cam_d.clip_start = 0.002; cam_d.clip_end = 10
cam_d.sensor_width = 36
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 22

# ---------------------------------------------------------------- rendering
sc.render.engine = "CYCLES"
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "HIP"; pr.refresh_devices()
    gpu = False
    for d in pr.devices:
        d.use = d.type == "HIP"; gpu |= d.use
    sc.cycles.device = "GPU" if gpu else "CPU"
except Exception as e:  # noqa
    print("GPU saknas, kör på CPU:", e); sc.cycles.device = "CPU"
sc.cycles.samples = A["samples"]
sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = A["res"]
sc.render.film_transparent = A["transparent"]
sc.view_settings.view_transform = A.get("view", "AgX")
sc.view_settings.look = A.get("look", "AgX - Medium High Contrast")
sc.view_settings.exposure = A.get("exposure", 0.0)
im = sc.render.image_settings
im.file_format = "PNG"; im.color_mode = "RGBA"; im.color_depth = "16"


def place(az, el, lens, fill=0.80, fstop=22):
    cam_d.dof.aperture_fstop = fstop
    cam_d.lens = lens
    half = (cam_d.sensor_width / 2) / lens
    dist = R / (half * fill)
    a, e = math.radians(az), math.radians(el)
    pos = Vector((dist * math.cos(e) * math.sin(a), -dist * math.cos(e) * math.cos(a), dist * math.sin(e)))
    cam.location = pos
    cam.rotation_euler = (-pos).to_track_quat("-Z", "Y").to_euler()
    cam_d.dof.focus_distance = dist - R * 0.9
    rig.rotation_euler = (-e, 0, a)   # ljuset följer kameran: samma produktljus från alla håll
    if floor:
        floor.hide_render = el < -2


if A["blend"]:
    place(*A["angles"][0][1:])
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=A["blend"], compress=True)
    print("sparade", A["blend"])

if A["render"]:
    os.makedirs(A["out"], exist_ok=True)
    for ang in A["angles"]:
        name, az, el, lens = ang[:4]
        place(az, el, lens, *ang[4:])
        sc.render.filepath = os.path.join(A["out"], f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print("renderade", sc.render.filepath)
