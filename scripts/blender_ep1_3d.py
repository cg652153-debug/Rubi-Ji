import math
import os
import random
from pathlib import Path

import bpy
from mathutils import Vector

OUT_DIR = Path("/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/08967889-31dc-4525-8f6d-b427e8309df2/scratch/blender_ep1")
FRAMES_DIR = OUT_DIR / "frames"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)

RES_X = int(os.environ.get("RES_X", "960"))
RES_Y = int(os.environ.get("RES_Y", "540"))
SAMPLES = int(os.environ.get("SAMPLES", "8"))
TEST_ONLY = os.environ.get("TEST_ONLY", "0") == "1"

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 240
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(FRAMES_DIR / "f_")

    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = SAMPLES
    scene.eevee.use_bloom = True
    scene.eevee.bloom_intensity = 0.06
    scene.eevee.bloom_radius = 4.5
    scene.eevee.bloom_threshold = 1.4
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 0.8
    scene.eevee.shadow_cube_size = "1024"
    scene.eevee.shadow_cascade_size = "1024"
    scene.eevee.use_ssr = True

    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = -0.35
    return scene

def make_mat(name, color, metallic=0.0, roughness=0.55, emission=None, emission_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return m

def make_tile_mat(name, col1, col2, mortar, scale=6.0, roughness=0.72):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    coord = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Color1"].default_value = (*col1, 1.0)
    brick.inputs["Color2"].default_value = (*col2, 1.0)
    brick.inputs["Mortar"].default_value = (*mortar, 1.0)
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = 0.025
    brick.inputs["Brick Width"].default_value = 0.55
    brick.inputs["Row Height"].default_value = 0.55
    brick.offset = 0.0
    nt.links.new(coord.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def add_obj(op_fn, name, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), smooth=False, **kwargs):
    op_fn(**kwargs)
    obj = bpy.context.active_object
    obj.name = name
    obj.location = loc
    obj.rotation_euler = rot
    obj.scale = scale
    if mat is not None:
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)
    if smooth and obj.type == "MESH":
        bpy.ops.object.shade_smooth()
    return obj

def make_empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.location = loc
    bpy.context.collection.objects.link(e)
    return e

def set_world_color(scene, col, strength=0.55):
    w = bpy.data.worlds.new("World")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*col, 1.0)
    bg.inputs["Strength"].default_value = strength
    return bg

def point_camera_at(cam, target_loc):
    direction = Vector(target_loc) - cam.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam.rotation_euler = rot_quat.to_euler()

def key_cam(cam, frame, loc, target, lens=35):
    cam.location = loc
    cam.data.lens = lens
    point_camera_at(cam, target)
    cam.keyframe_insert(data_path="location", frame=frame)
    cam.keyframe_insert(data_path="rotation_euler", frame=frame)
    cam.data.keyframe_insert(data_path="lens", frame=frame)

def key_hide(obj, hide_frames, show_frames):
    for fr in hide_frames:
        obj.hide_render = True
        obj.hide_viewport = True
        obj.keyframe_insert("hide_render", frame=fr)
    for fr in show_frames:
        obj.hide_render = False
        obj.hide_viewport = False
        obj.keyframe_insert("hide_render", frame=fr)

# ------------------------------------------------------------------
# Stylized 3D Cartoon Character (rich colors, natural arms, clean face)
# ------------------------------------------------------------------
def build_character(prefix, loc, jacket_col, accent_col, pants_col, is_maya=False, smug=False):
    root = make_empty(f"{prefix}_root", loc)
    m_skin = make_mat(f"{prefix}_skin", (0.93, 0.93, 0.95), roughness=0.42)
    m_jacket = make_mat(f"{prefix}_jacket", jacket_col, roughness=0.68)
    m_accent = make_mat(f"{prefix}_accent", accent_col, roughness=0.58)
    m_pants = make_mat(f"{prefix}_pants", pants_col, roughness=0.80)
    m_shoe = make_mat(f"{prefix}_shoe", (0.06, 0.25, 0.72) if not is_maya else (0.72, 0.08, 0.12), roughness=0.40)
    m_sole = make_mat(f"{prefix}_sole", (0.85, 0.85, 0.88), roughness=0.55)
    m_dark = make_mat(f"{prefix}_dark", (0.025, 0.025, 0.04), roughness=0.25)
    m_hair = make_mat(f"{prefix}_hair", (0.08, 0.06, 0.07), roughness=0.52)

    # Legs + crisp sneakers
    for side, sx in [("L", -0.14), ("R", 0.14)]:
        leg = add_obj(bpy.ops.mesh.primitive_cylinder_add, f"{prefix}_leg_{side}", m_pants,
                      loc=(sx, 0, 0.44), scale=(0.11, 0.11, 0.36), smooth=True, vertices=18)
        leg.parent = root
        shoe = add_obj(bpy.ops.mesh.primitive_uv_sphere_add, f"{prefix}_shoe_{side}", m_shoe,
                       loc=(sx, 0.08, 0.11), scale=(0.12, 0.22, 0.10), smooth=True, segments=16, ring_count=10)
        shoe.parent = root
        sole = add_obj(bpy.ops.mesh.primitive_cylinder_add, f"{prefix}_sole_{side}", m_sole,
                       loc=(sx, 0.07, 0.03), scale=(0.11, 0.20, 0.028), smooth=True, vertices=14)
        sole.parent = root

    # Rounded stylized torso
    torso = add_obj(bpy.ops.mesh.primitive_cylinder_add, f"{prefix}_torso", m_jacket,
                    loc=(0, 0, 1.06), scale=(0.30, 0.22, 0.38), smooth=True, vertices=24)
    torso.parent = root
    collar = add_obj(bpy.ops.mesh.primitive_torus_add, f"{prefix}_collar", m_jacket,
                     loc=(0, 0, 1.43), major_radius=0.19, minor_radius=0.055, smooth=True)
    collar.parent = root

    if not is_maya:
        for sx in (-0.07, 0.07):
            st = add_obj(bpy.ops.mesh.primitive_cylinder_add, f"{prefix}_str_{sx}", m_skin,
                         loc=(sx, 0.21, 1.25), scale=(0.015, 0.015, 0.14), smooth=True, vertices=8)
            st.parent = root
        pocket = add_obj(bpy.ops.mesh.primitive_cube_add, f"{prefix}_pocket", m_jacket,
                         loc=(0, 0.19, 0.90), scale=(0.20, 0.04, 0.10))
        pocket.parent = root
    else:
        stripe = add_obj(bpy.ops.mesh.primitive_cube_add, f"{prefix}_stripe", m_accent,
                         loc=(0, 0.18, 1.06), scale=(0.08, 0.04, 0.36))
        stripe.parent = root

    # Head pivot
    head_piv = make_empty(f"{prefix}_head_piv", (0, 0, 1.48))
    head_piv.parent = root
    head = add_obj(bpy.ops.mesh.primitive_uv_sphere_add, f"{prefix}_head", m_skin,
                   loc=(0, 0, 0.30), scale=(0.36, 0.34, 0.36), smooth=True, segments=32, ring_count=20)
    head.parent = head_piv

    # Expressive face
    brows = {}
    for side, sx in [("L", -0.115), ("R", 0.115)]:
        eye = add_obj(bpy.ops.mesh.primitive_uv_sphere_add, f"{prefix}_eye_{side}", m_dark,
                      loc=(sx, 0.30, 0.32), scale=(0.045, 0.025, 0.055 if not smug else 0.038),
                      smooth=True, segments=12, ring_count=8)
        eye.parent = head_piv
        b = add_obj(bpy.ops.mesh.primitive_cube_add, f"{prefix}_brow_{side}", m_dark,
                    loc=(sx, 0.31, 0.42 if not smug else (0.40 if side == "L" else 0.43)),
                    scale=(0.068, 0.014, 0.014),
                    rot=(0, -0.05 if smug and side == "L" else (0.18 if side == "R" else -0.15), 0))
        b.parent = head_piv
        brows[side] = b

    mouth = add_obj(bpy.ops.mesh.primitive_cube_add, f"{prefix}_mouth", m_dark,
                    loc=(0.01 if smug else 0, 0.32, 0.18),
                    rot=(0, -0.12 if smug else 0, 0),
                    scale=(0.095, 0.015, 0.016))
    mouth.parent = head_piv

    if is_maya:
        cap_h = add_obj(bpy.ops.mesh.primitive_uv_sphere_add, f"{prefix}_hair", m_hair,
                        loc=(0, -0.04, 0.37), scale=(0.37, 0.35, 0.28), smooth=True, segments=22, ring_count=14)
        cap_h.parent = head_piv
        pony = add_obj(bpy.ops.mesh.primitive_cone_add, f"{prefix}_pony", m_hair,
                       loc=(0, -0.46, 0.35), rot=(-1.35, 0, 0), scale=(0.13, 0.13, 0.28), smooth=True)
        pony.parent = head_piv

    # Articulated arms (natural resting angles hanging DOWN, rotating forward on +X/Y!)
    arms = {}
    for side, sx in [("L", -0.35), ("R", 0.35)]:
        piv = make_empty(f"{prefix}_arm_piv_{side}", (sx, 0, 1.32))
        piv.parent = root
        arm = add_obj(bpy.ops.mesh.primitive_cylinder_add, f"{prefix}_arm_{side}",
                      m_accent if is_maya else m_jacket,
                      loc=(0, 0, -0.22), scale=(0.09, 0.09, 0.23), smooth=True, vertices=16)
        arm.parent = piv
        hand = add_obj(bpy.ops.mesh.primitive_uv_sphere_add, f"{prefix}_hand_{side}", m_skin,
                       loc=(0, 0, -0.47), scale=(0.095, 0.095, 0.095), smooth=True, segments=14, ring_count=10)
        hand.parent = piv
        piv.rotation_euler = (0.08, 0.10 if side == "L" else -0.10, 0)
        arms[side] = piv

    return {"root": root, "head": head_piv, "arms": arms, "brows": brows, "mouth": mouth}

# ------------------------------------------------------------------
# Shot 1 Arena: Macro Brass Pocket Dial (offset x = -40)
# ------------------------------------------------------------------
def build_dial_shot(scene):
    ox = -40.0
    add_obj(bpy.ops.mesh.primitive_plane_add, "Dial_Floor",
            make_mat("Dark_Stage", (0.03, 0.04, 0.07), roughness=0.22, metallic=0.35),
            loc=(ox, 0, 0), scale=(24, 24, 1))

    dial_root = make_empty("Dial_Root", (ox, 0, 1.65))
    m_brass = make_mat("Brass", (0.82, 0.58, 0.19), metallic=0.95, roughness=0.22)
    m_face = make_mat("Dial_Face", (0.02, 0.03, 0.05), metallic=0.2, roughness=0.16)
    m_ring = make_mat("Dial_Ring", (0.08, 0.92, 0.38), emission=(0.08, 0.95, 0.42), emission_strength=4.2)
    m_gold = make_mat("Coin_Gold", (0.95, 0.72, 0.14), metallic=0.96, roughness=0.20,
                      emission=(0.95, 0.70, 0.12), emission_strength=0.18)

    body = add_obj(bpy.ops.mesh.primitive_cylinder_add, "Dial_Body", m_brass,
                   loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), scale=(1.05, 1.05, 0.22), smooth=True, vertices=56)
    body.parent = dial_root
    bezel = add_obj(bpy.ops.mesh.primitive_torus_add, "Dial_Bezel", m_brass,
                    loc=(0, -0.20, 0), rot=(math.pi / 2, 0, 0), major_radius=0.98, minor_radius=0.075, smooth=True)
    bezel.parent = dial_root
    face = add_obj(bpy.ops.mesh.primitive_cylinder_add, "Dial_Face", m_face,
                   loc=(0, -0.21, 0), rot=(math.pi / 2, 0, 0), scale=(0.90, 0.90, 0.04), smooth=True, vertices=48)
    face.parent = dial_root
    ring = add_obj(bpy.ops.mesh.primitive_torus_add, "Dial_GlowRing", m_ring,
                   loc=(0, -0.24, 0), rot=(math.pi / 2, 0, 0), major_radius=0.72, minor_radius=0.045, smooth=True)
    ring.parent = dial_root
    crown = add_obj(bpy.ops.mesh.primitive_cylinder_add, "Dial_Crown", m_brass,
                    loc=(0, 0, 1.18), scale=(0.15, 0.15, 0.18), smooth=True, vertices=24)
    crown.parent = dial_root
    bail = add_obj(bpy.ops.mesh.primitive_torus_add, "Dial_Bail", m_brass,
                   loc=(0, 0, 1.42), rot=(math.pi / 2, 0, 0), major_radius=0.25, minor_radius=0.042, smooth=True)
    bail.parent = dial_root

    # 3D text "90%" centered cleanly inside ring
    bpy.ops.object.text_add(location=(0, -0.26, 0.04), rotation=(math.pi / 2, 0, 0))
    txt = bpy.context.active_object
    txt.name = "Dial_Text"
    txt.data.body = "90%"
    txt.data.align_x = "CENTER"
    txt.data.align_y = "CENTER"
    txt.data.size = 0.56
    txt.data.extrude = 0.035
    txt.data.materials.append(m_ring)
    txt.parent = dial_root

    # Small padlock silhouette at top
    lk = add_obj(bpy.ops.mesh.primitive_cube_add, "Lock_Body", m_brass,
                 loc=(0, -0.26, 0.50), scale=(0.10, 0.04, 0.085))
    lk.parent = dial_root
    lkr = add_obj(bpy.ops.mesh.primitive_torus_add, "Lock_Shackle", m_brass,
                  loc=(0, -0.26, 0.60), rot=(math.pi / 2, 0, 0), major_radius=0.065, minor_radius=0.018, smooth=True)
    lkr.parent = dial_root

    # Color flip GREEN -> CRIMSON RED at frame 42!
    bsdf = m_ring.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Emission Color"].default_value = (0.08, 0.95, 0.42, 1.0)
    bsdf.inputs["Emission Color"].keyframe_insert("default_value", frame=1)
    bsdf.inputs["Emission Color"].keyframe_insert("default_value", frame=38)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.10, 0.12, 1.0)
    bsdf.inputs["Emission Color"].keyframe_insert("default_value", frame=46)
    bsdf.inputs["Emission Color"].keyframe_insert("default_value", frame=72)

    dial_root.rotation_euler = (0.08, -0.28, -0.35)
    dial_root.keyframe_insert("rotation_euler", frame=1)
    dial_root.rotation_euler = (0.02, 0.05, 0.02)
    dial_root.keyframe_insert("rotation_euler", frame=44)
    dial_root.rotation_euler = (-0.04, 0.15, 0.28)
    dial_root.keyframe_insert("rotation_euler", frame=72)

    # Orbiting metallic 3D gold coins!
    rng = random.Random(7)
    for i in range(12):
        ang0 = i * (2 * math.pi / 12)
        rad = rng.uniform(1.65, 2.55)
        hz = rng.uniform(0.75, 2.75)
        coin = add_obj(bpy.ops.mesh.primitive_cylinder_add, f"OrbitCoin_{i}", m_gold,
                       scale=(0.18, 0.18, 0.032), smooth=True, vertices=24)
        for fr in (1, 24, 48, 72):
            a = ang0 + (fr / 24.0) * 1.35
            coin.location = (ox + math.cos(a) * rad, math.sin(a) * rad * 0.78, hz + math.sin(a * 2) * 0.16)
            coin.rotation_euler = (fr * 0.12 + i, fr * 0.09, i)
            coin.keyframe_insert("location", frame=fr)
            coin.keyframe_insert("rotation_euler", frame=fr)

    for nm, lc, en, col in [
        ("Dial_Key", (ox - 3.2, -4.5, 4.5), 140, (1.0, 0.91, 0.76)),
        ("Dial_Rim", (ox + 3.6, 2.8, 3.2), 180, (0.30, 0.78, 1.0)),
    ]:
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.energy = en
        ld.color = col
        ld.size = 2.8
        lo = bpy.data.objects.new(nm, ld)
        lo.location = lc
        point_camera_at(lo, (ox, 0, 1.65))
        bpy.context.collection.objects.link(lo)

# ------------------------------------------------------------------
# Shot 2 & 3 Arena: Rich Stylized 3D School Courtyard (center x = 0)
# ------------------------------------------------------------------
def build_courtyard(scene):
    m_ground = make_tile_mat("Ground_Tile", (0.58, 0.54, 0.47), (0.50, 0.46, 0.40), (0.30, 0.28, 0.25), scale=1.2, roughness=0.78)
    m_grass = make_mat("Grass", (0.16, 0.44, 0.14), roughness=0.90)
    m_brick = make_mat("School_Brick", (0.58, 0.26, 0.18), roughness=0.84)
    m_trim = make_mat("Trim", (0.80, 0.76, 0.68), roughness=0.62)
    m_win = make_mat("Window_Glass", (0.24, 0.50, 0.80), roughness=0.14, metallic=0.45,
                     emission=(0.24, 0.50, 0.82), emission_strength=0.14)
    m_wood = make_mat("Bench_Wood", (0.44, 0.25, 0.12), roughness=0.75)
    m_trunk = make_mat("Trunk", (0.30, 0.18, 0.10), roughness=0.92)
    m_leaf1 = make_mat("Leaf1", (0.14, 0.44, 0.12), roughness=0.78)
    m_leaf2 = make_mat("Leaf2", (0.28, 0.58, 0.18), roughness=0.78)

    add_obj(bpy.ops.mesh.primitive_plane_add, "Courtyard_Floor", m_ground, loc=(0, 0, 0), scale=(22, 22, 1))
    add_obj(bpy.ops.mesh.primitive_cube_add, "Grass_Strip_L", m_grass, loc=(-8.5, 4.5, 0.04), scale=(3.5, 7, 0.04))
    add_obj(bpy.ops.mesh.primitive_cube_add, "Grass_Strip_R", m_grass, loc=(8.5, 4.5, 0.04), scale=(3.5, 7, 0.04))

    # School facade (front face at y = 7.30) — offsets separated cleanly (zero Z-fighting!)
    add_obj(bpy.ops.mesh.primitive_cube_add, "School_Main", m_brick, loc=(0, 9.5, 3.6), scale=(11.5, 2.2, 3.6))
    add_obj(bpy.ops.mesh.primitive_cube_add, "School_RoofTrim", m_trim, loc=(0, 9.2, 7.28), scale=(11.8, 2.5, 0.28))
    add_obj(bpy.ops.mesh.primitive_cube_add, "School_Base", m_trim, loc=(0, 7.18, 0.24), scale=(11.5, 0.12, 0.24))
    add_obj(bpy.ops.mesh.primitive_cube_add, "Door_Frame", m_trim, loc=(0, 7.16, 1.48), scale=(1.44, 0.10, 1.48))
    add_obj(bpy.ops.mesh.primitive_cube_add, "School_Door", make_mat("Door", (0.16, 0.26, 0.42), roughness=0.52),
            loc=(0, 7.04, 1.38), scale=(1.22, 0.08, 1.36))
    add_obj(bpy.ops.mesh.primitive_cube_add, "Door_Split", m_trim, loc=(0, 6.94, 1.38), scale=(0.045, 0.03, 1.34))

    for wx in (-8.5, -5.5, -2.8, 2.8, 5.5, 8.5):
        for wz in (2.4, 5.1):
            add_obj(bpy.ops.mesh.primitive_cube_add, f"WinF_{wx}_{wz}", m_trim,
                    loc=(wx, 7.18, wz), scale=(0.98, 0.09, 1.04))
            add_obj(bpy.ops.mesh.primitive_cube_add, f"Win_{wx}_{wz}", m_win,
                    loc=(wx, 7.07, wz), scale=(0.84, 0.06, 0.90))
            add_obj(bpy.ops.mesh.primitive_cube_add, f"WinV_{wx}_{wz}", m_trim,
                    loc=(wx, 6.99, wz), scale=(0.045, 0.03, 0.90))
            add_obj(bpy.ops.mesh.primitive_cube_add, f"WinH_{wx}_{wz}", m_trim,
                    loc=(wx, 6.99, wz), scale=(0.84, 0.03, 0.045))

    # Benches
    for bx in (-4.4, 4.4):
        add_obj(bpy.ops.mesh.primitive_cube_add, f"Bench_{bx}", m_wood, loc=(bx, 6.1, 0.48), scale=(1.1, 0.34, 0.06))
        add_obj(bpy.ops.mesh.primitive_cube_add, f"BenchLegL_{bx}", m_trim, loc=(bx - 0.85, 6.1, 0.24), scale=(0.08, 0.30, 0.24))
        add_obj(bpy.ops.mesh.primitive_cube_add, f"BenchLegR_{bx}", m_trim, loc=(bx + 0.85, 6.1, 0.24), scale=(0.08, 0.30, 0.24))

    # Stylized low-poly trees
    for tx, ty, sc in [(-7.2, 3.0, 1.15), (-9.2, 5.8, 0.95), (7.2, 3.0, 1.10), (9.2, 5.8, 0.95)]:
        add_obj(bpy.ops.mesh.primitive_cylinder_add, f"Trunk_{tx}", m_trunk, loc=(tx, ty, 1.1 * sc),
                scale=(0.24 * sc, 0.24 * sc, 1.1 * sc), vertices=8)
        add_obj(bpy.ops.mesh.primitive_ico_sphere_add, f"Crown1_{tx}", m_leaf1,
                loc=(tx, ty, 2.75 * sc), scale=(1.28 * sc, 1.28 * sc, 1.18 * sc), subdivisions=1)
        add_obj(bpy.ops.mesh.primitive_ico_sphere_add, f"Crown2_{tx}", m_leaf2,
                loc=(tx + 0.55 * sc, ty - 0.35 * sc, 3.30 * sc), scale=(0.82 * sc, 0.82 * sc, 0.78 * sc), subdivisions=1)

    # Background cheering students (arms swing FORWARD & UP cleanly!)
    crowd_cols = [(0.80, 0.58, 0.14), (0.20, 0.48, 0.76), (0.45, 0.28, 0.68),
                  (0.16, 0.56, 0.34), (0.76, 0.32, 0.16), (0.34, 0.40, 0.48)]
    for i, (cx, cy) in enumerate([(-4.6, 3.8), (-3.0, 4.4), (-1.4, 4.8), (1.4, 4.7), (3.0, 4.2), (4.6, 3.7)]):
        ch = build_character(f"BG_{i}", (cx, cy, 0), crowd_cols[i], crowd_cols[i], (0.14, 0.16, 0.22))
        ch["root"].rotation_euler = (0, 0, math.atan2(-cx, -cy))
        ch["root"].scale = (0.86, 0.86, 0.86)
        for fr in (73, 88, 104, 120, 136, 152, 168):
            up = (fr // 16 + i) % 2 == 0
            ch["arms"]["L"].rotation_euler = (2.35 if up else 0.15, 0.18 if up else 0.08, 0)
            ch["arms"]["R"].rotation_euler = (2.35 if up else 0.15, -0.18 if up else -0.08, 0)
            ch["arms"]["L"].keyframe_insert("rotation_euler", frame=fr)
            ch["arms"]["R"].keyframe_insert("rotation_euler", frame=fr)
        for fr in (170, 240):
            ch["arms"]["L"].rotation_euler = (0.08, 0.10, 0)
            ch["arms"]["R"].rotation_euler = (0.08, -0.10, 0)
            ch["arms"]["L"].keyframe_insert("rotation_euler", frame=fr)
            ch["arms"]["R"].keyframe_insert("rotation_euler", frame=fr)

    # MAIN HERO (Royal Blue Hoodie, smug brows!) & RIVAL MAYA (Red Varsity Jacket)
    hero = build_character("Hero", (-1.50, 0.0, 0.0),
                           jacket_col=(0.06, 0.30, 0.78), accent_col=(0.92, 0.94, 0.96),
                           pants_col=(0.12, 0.16, 0.24), is_maya=False, smug=True)
    hero["root"].rotation_euler = (0, 0, -math.pi / 2 + 0.35)

    maya = build_character("Maya", (1.50, 0.0, 0.0),
                           jacket_col=(0.76, 0.09, 0.13), accent_col=(0.90, 0.88, 0.84),
                           pants_col=(0.14, 0.16, 0.22), is_maya=True, smug=False)
    maya["root"].rotation_euler = (0, 0, math.pi / 2 - 0.35)

    # Natural RPS arm pump (+X lifts forward toward opponent!)
    for fr, ang in [(73, 1.15), (82, 1.65), (90, 0.95), (98, 1.65), (106, 0.95), (114, 1.45)]:
        hero["arms"]["R"].rotation_euler = (ang, -0.08, 0)
        hero["arms"]["R"].keyframe_insert("rotation_euler", frame=fr)
        maya["arms"]["L"].rotation_euler = (ang, 0.08, 0)
        maya["arms"]["L"].keyframe_insert("rotation_euler", frame=fr)

    hero["arms"]["L"].rotation_euler = (0.08, 0.10, 0)
    hero["arms"]["L"].keyframe_insert("rotation_euler", frame=73)
    hero["arms"]["L"].keyframe_insert("rotation_euler", frame=168)

    hero["head"].rotation_euler = (0, 0, 0)
    hero["head"].keyframe_insert("rotation_euler", frame=110)
    hero["head"].rotation_euler = (-0.06, 0.06, 0.16)
    hero["head"].keyframe_insert("rotation_euler", frame=132)
    hero["head"].rotation_euler = (0.04, -0.04, 0.10)
    hero["head"].keyframe_insert("rotation_euler", frame=166)

    # Maya jumps back in shock! (Arms shoot FORWARD & UP!)
    maya["root"].location = (1.50, 0.0, 0.0)
    maya["root"].keyframe_insert("location", frame=112)
    maya["root"].location = (1.82, 0.0, 0.34)
    maya["root"].keyframe_insert("location", frame=122)
    maya["root"].location = (2.02, 0.0, 0.0)
    maya["root"].keyframe_insert("location", frame=134)
    maya["arms"]["R"].rotation_euler = (0.08, -0.10, 0)
    maya["arms"]["R"].keyframe_insert("rotation_euler", frame=112)
    maya["arms"]["R"].rotation_euler = (2.25, -0.25, 0)
    maya["arms"]["R"].keyframe_insert("rotation_euler", frame=124)
    maya["arms"]["L"].rotation_euler = (2.25, 0.25, 0)
    maya["arms"]["L"].keyframe_insert("rotation_euler", frame=124)

    # Victory 3D metallic gold coin burst (hidden cleanly via z=-12 before/after!)
    m_vcoin = make_mat("Victory_Coin", (0.94, 0.68, 0.12), metallic=0.96, roughness=0.22,
                       emission=(0.95, 0.68, 0.10), emission_strength=0.14)
    rng = random.Random(21)
    for i in range(20):
        c = add_obj(bpy.ops.mesh.primitive_cylinder_add, f"V_Coin_{i}", m_vcoin,
                    loc=(-1.50, 0, -12.0), scale=(0.14, 0.14, 0.025), smooth=True, vertices=18)
        c.location = (-1.50, 0, -12.0)
        c.keyframe_insert("location", frame=1)
        c.keyframe_insert("location", frame=113)
        vx = rng.uniform(-1.8, 1.8)
        vy = rng.uniform(-1.1, 1.1)
        vz = rng.uniform(3.0, 4.6)
        for step in range(0, 52, 7):
            tt = step / 24.0
            c.location = (-1.50 + vx * tt, vy * tt, max(0.08, 1.55 + vz * tt - 4.9 * tt * tt))
            c.rotation_euler = (tt * 9 + i, tt * 6, i)
            c.keyframe_insert("location", frame=114 + step)
            c.keyframe_insert("rotation_euler", frame=114 + step)
        c.location = (-1.50, 0, -12.0)
        c.keyframe_insert("location", frame=169)

    # SHOT 3 (frames 169 -> 240): Dark grumpy 3D storm cloud (parked at z=24 until frame 169!)
    cloud_piv = make_empty("Storm_Cloud", (-1.50, 0, 24.0))
    m_cloud = make_mat("Cloud_Dark", (0.14, 0.16, 0.21), roughness=0.96)
    m_cdark = make_mat("Cloud_Face", (0.02, 0.02, 0.03), roughness=0.4)
    for ox, oy, oz, sc in [
        (0, 0, 0, (0.92, 0.65, 0.48)), (-0.65, 0.08, -0.08, (0.58, 0.50, 0.38)),
        (0.68, -0.05, -0.06, (0.62, 0.52, 0.40)), (-0.28, -0.1, 0.28, (0.55, 0.48, 0.38)),
        (0.32, 0.05, 0.24, (0.50, 0.45, 0.35)),
    ]:
        p = add_obj(bpy.ops.mesh.primitive_uv_sphere_add, f"CloudPuff_{ox}", m_cloud,
                    loc=(ox, oy, oz), scale=sc, smooth=True, segments=18, ring_count=12)
        p.parent = cloud_piv
    for sx in (-0.22, 0.22):
        ce = add_obj(bpy.ops.mesh.primitive_uv_sphere_add, f"CloudEye_{sx}",
                     make_mat("Cloud_Eye", (0.95, 0.96, 0.98), emission=(0.95, 0.96, 0.98), emission_strength=0.35),
                     loc=(sx, -0.62, 0.02), scale=(0.08, 0.04, 0.08), smooth=True)
        ce.parent = cloud_piv
        # Grumpy V-brows!
        cb = add_obj(bpy.ops.mesh.primitive_cube_add, f"CloudBrow_{sx}", m_cdark,
                     loc=(sx, -0.66, 0.13), rot=(0, 0.38 if sx < 0 else -0.38, 0), scale=(0.13, 0.02, 0.026))
        cb.parent = cloud_piv

    cloud_piv.location = (-1.50, 0, 24.0)
    cloud_piv.keyframe_insert("location", frame=1)
    cloud_piv.keyframe_insert("location", frame=168)
    cloud_piv.location = (-1.50, 0, 3.05)
    cloud_piv.keyframe_insert("location", frame=169)
    cloud_piv.location = (-1.50, 0, 2.94)
    cloud_piv.keyframe_insert("location", frame=205)
    cloud_piv.location = (-1.50, 0, 3.06)
    cloud_piv.keyframe_insert("location", frame=240)
    for fc in cloud_piv.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            if kp.co[0] == 168:
                kp.interpolation = "CONSTANT"

    # Slumped sad hero pose
    hero["head"].rotation_euler = (0.36, 0, 0)
    hero["head"].keyframe_insert("rotation_euler", frame=170)
    hero["arms"]["L"].rotation_euler = (0.04, 0.05, 0)
    hero["arms"]["L"].keyframe_insert("rotation_euler", frame=170)
    hero["arms"]["R"].rotation_euler = (0.04, -0.05, 0)
    hero["arms"]["R"].keyframe_insert("rotation_euler", frame=170)

    maya["root"].rotation_euler = (0, 0, math.pi / 2 - 0.12)
    maya["root"].keyframe_insert("rotation_euler", frame=170)
    maya["arms"]["L"].rotation_euler = (-0.15, 0.28, 0)
    maya["arms"]["R"].rotation_euler = (-0.15, -0.28, 0)
    maya["arms"]["L"].keyframe_insert("rotation_euler", frame=170)
    maya["arms"]["R"].keyframe_insert("rotation_euler", frame=170)

    # Glossy puddle under Hero
    m_puddle = make_mat("Puddle", (0.10, 0.28, 0.52), roughness=0.06, metallic=0.45)
    puddle = add_obj(bpy.ops.mesh.primitive_cylinder_add, "Puddle", m_puddle,
                     loc=(-1.50, 0, 0.014), scale=(0.01, 0.01, 0.01), smooth=True, vertices=36)
    puddle.keyframe_insert("scale", frame=168)
    puddle.scale = (1.35, 1.12, 0.014)
    puddle.keyframe_insert("scale", frame=235)

    # Soft blue 3D raindrops (not harsh white lasers!)
    m_drop = make_mat("RainDrop", (0.42, 0.68, 0.96), roughness=0.12,
                      emission=(0.35, 0.62, 0.95), emission_strength=0.45)
    for i in range(42):
        rx = -1.50 + rng.uniform(-0.88, 0.88)
        ry = rng.uniform(-0.55, 0.55)
        dr = add_obj(bpy.ops.mesh.primitive_cylinder_add, f"Drop_{i}", m_drop,
                     loc=(rx, ry, -4.0), scale=(0.013, 0.013, 0.18), vertices=6)
        key_hide(dr, [1, 168], [169, 240])
        phase = i * 2
        for fr in range(169, 241, 2):
            zz = 2.75 - ((fr - 169 + phase) * 0.28) % 2.80
            dr.location = (rx, ry, zz)
            dr.keyframe_insert("location", frame=fr)

    # Balanced golden-afternoon sunlight + cool shadow fill
    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 2.6
    sun_d.angle = 0.08
    sun_d.color = (1.0, 0.92, 0.78)
    sun = bpy.data.objects.new("Sun", sun_d)
    sun.rotation_euler = (0.78, 0.20, -0.55)
    bpy.context.collection.objects.link(sun)

    sun_d.keyframe_insert("energy", frame=168)
    sun_d.energy = 1.65
    sun_d.keyframe_insert("energy", frame=170)

    # World sky shift
    bg = set_world_color(scene, (0.04, 0.05, 0.08), 0.55)
    bg.inputs["Color"].keyframe_insert("default_value", frame=72)
    bg.inputs["Color"].default_value = (0.28, 0.56, 0.92, 1.0)
    bg.inputs["Color"].keyframe_insert("default_value", frame=73)
    bg.inputs["Color"].keyframe_insert("default_value", frame=168)
    bg.inputs["Color"].default_value = (0.20, 0.34, 0.55, 1.0)
    bg.inputs["Color"].keyframe_insert("default_value", frame=171)

def build_camera(scene):
    cam_d = bpy.data.cameras.new("MainCam")
    cam = bpy.data.objects.new("MainCam", cam_d)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    ox = -40.0
    # Shot 1: Properly framed macro dial orbit (shows full bail + orbiting coins!)
    key_cam(cam, 1,  (ox - 2.6, -5.8, 2.5), (ox, 0, 1.65), lens=38)
    key_cam(cam, 40, (ox + 0.1, -4.9, 1.95), (ox, 0, 1.65), lens=42)
    key_cam(cam, 72, (ox + 2.2, -5.2, 2.15), (ox, 0, 1.65), lens=40)

    # Shot 2: Sweeping 100-degree courtyard arc
    key_cam(cam, 73,  (3.8, -4.2, 2.0), (-0.3, 0.0, 1.25), lens=32)
    key_cam(cam, 112, (0.0, -5.5, 1.80), (0.0, 0.0, 1.35), lens=30)
    key_cam(cam, 145, (-3.4, -4.4, 2.15), (-0.5, 0.0, 1.45), lens=34)
    key_cam(cam, 168, (-2.6, -5.0, 2.20), (-0.3, 0.0, 1.35), lens=34)

    # Shot 3: Dolly pullback revealing grumpy raincloud vs dry Maya!
    key_cam(cam, 169, (-1.60, -4.2, 1.90), (-1.45, 0.0, 1.65), lens=36)
    key_cam(cam, 205, (-0.30, -5.6, 2.15), (-0.30, 0.0, 1.55), lens=32)
    key_cam(cam, 240, (0.25, -6.8, 2.35), (-0.15, 0.0, 1.50), lens=31)

    act = cam.animation_data.action
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            if kp.co[0] in (72, 168):
                kp.interpolation = "CONSTANT"

def main():
    scene = reset_scene()
    build_dial_shot(scene)
    build_courtyard(scene)
    build_camera(scene)

    if TEST_ONLY:
        for fr in (24, 128, 215):
            scene.frame_set(fr)
            scene.render.filepath = str(OUT_DIR / f"test_v2_f{fr}.png")
            bpy.ops.render.render(write_still=True)
            print("Saved v2 test frame", fr)
    else:
        bpy.ops.render.render(animation=True)
        print("Finished rendering 240 REAL 3D frames!")

if __name__ == "__main__":
    main()
