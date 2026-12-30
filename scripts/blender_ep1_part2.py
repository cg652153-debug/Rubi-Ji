import math
import os
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import blender_ep1_3d as b

OUT_DIR = Path("/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/08967889-31dc-4525-8f6d-b427e8309df2/scratch/blender_ep1")
FRAMES_DIR = OUT_DIR / "frames_part2"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)

RES_X = int(os.environ.get("RES_X", "854"))
RES_Y = int(os.environ.get("RES_Y", "480"))
SAMPLES = int(os.environ.get("SAMPLES", "4"))
TEST_ONLY = os.environ.get("TEST_ONLY", "0") == "1"

def reset_p2():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 216
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(FRAMES_DIR / "p2_")

    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = SAMPLES
    scene.eevee.use_bloom = True
    scene.eevee.bloom_intensity = 0.08
    scene.eevee.bloom_radius = 4.5
    scene.eevee.bloom_threshold = 1.25
    scene.eevee.use_gtao = True
    scene.eevee.shadow_cube_size = "1024"
    scene.eevee.shadow_cascade_size = "1024"

    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = -0.35
    return scene

# ------------------------------------------------------------------
# SHOT 4 (frames 1..72): School Hallway Vending Machine Cascade (ox = 0)
# ------------------------------------------------------------------
def build_hallway():
    m_floor = b.make_tile_mat("Hall_Floor", (0.76, 0.72, 0.64), (0.68, 0.64, 0.56), (0.45, 0.42, 0.38), scale=1.4, roughness=0.42)
    m_wall = b.make_mat("Hall_Wall", (0.86, 0.80, 0.66), roughness=0.78)
    m_wainscot = b.make_mat("Hall_Low", (0.64, 0.72, 0.62), roughness=0.68)
    m_locker = b.make_mat("Locker_Teal", (0.16, 0.52, 0.56), metallic=0.35, roughness=0.40)
    m_locker_y = b.make_mat("Locker_Gold", (0.86, 0.66, 0.18), metallic=0.35, roughness=0.40)
    m_ceil_light = b.make_mat("Ceil_Light", (1.0, 0.96, 0.88), emission=(1.0, 0.95, 0.85), emission_strength=2.8)
    m_vm_body = b.make_mat("VM_Body", (0.88, 0.36, 0.16), metallic=0.25, roughness=0.38)
    m_vm_trim = b.make_mat("VM_Trim", (0.14, 0.16, 0.22), metallic=0.5, roughness=0.32)
    m_vm_glow = b.make_mat("VM_Glow", (0.95, 0.97, 1.0), emission=(0.88, 0.94, 1.0), emission_strength=1.4)

    b.add_obj(bpy.ops.mesh.primitive_plane_add, "Hall_Floor", m_floor, loc=(0, 0, 0), scale=(12, 16, 1))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "Hall_Back", m_wall, loc=(0, 9.0, 2.5), scale=(7.0, 0.2, 2.5))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "Hall_Wall_L", m_wall, loc=(-4.6, 1.0, 2.5), scale=(0.2, 10.0, 2.5))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "Hall_Wall_R", m_wall, loc=(4.6, 1.0, 2.5), scale=(0.2, 10.0, 2.5))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "Hall_Wain_L", m_wainscot, loc=(-4.38, 1.0, 0.75), scale=(0.04, 10.0, 0.75))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "Hall_Wain_R", m_wainscot, loc=(4.38, 1.0, 0.75), scale=(0.04, 10.0, 0.75))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "Hall_Ceil", b.make_mat("Ceil", (0.85, 0.84, 0.80)), loc=(0, 1.0, 4.9), scale=(6.0, 10.0, 0.15))

    for ly in (-1.5, 2.0, 5.5):
        b.add_obj(bpy.ops.mesh.primitive_cube_add, f"CLight_{ly}", m_ceil_light, loc=(0, ly, 4.72), scale=(0.9, 0.28, 0.04))

    # Row of lockers on left wall
    for i, ly in enumerate([-0.5, 0.35, 1.2, 2.05, 2.9, 3.75, 4.6]):
        lm = m_locker if i % 2 == 0 else m_locker_y
        b.add_obj(bpy.ops.mesh.primitive_cube_add, f"Locker_{i}", lm, loc=(-4.0, ly, 1.15), scale=(0.38, 0.38, 1.15))

    # Hero Vending Machine on right side! (front of body is vm_y - 0.58)
    vm_x, vm_y = 2.0, 1.6
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "VM_Body", m_vm_body, loc=(vm_x, vm_y, 1.25), scale=(0.92, 0.58, 1.25))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "VM_Trim", m_vm_trim, loc=(vm_x - 0.08, vm_y - 0.59, 1.48), scale=(0.74, 0.03, 0.78))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "VM_BackLit", m_vm_glow, loc=(vm_x - 0.08, vm_y - 0.625, 1.48), scale=(0.64, 0.015, 0.68))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "VM_Tray", m_vm_trim, loc=(vm_x - 0.08, vm_y - 0.62, 0.42), scale=(0.64, 0.08, 0.18))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "VM_Keypad", m_vm_trim, loc=(vm_x + 0.76, vm_y - 0.61, 1.38), scale=(0.10, 0.04, 0.34))

    # Shelves of colorful snack bags clearly visible in front of lit backplate!
    snack_cols = [(0.92, 0.18, 0.18), (0.16, 0.52, 0.92), (0.95, 0.78, 0.12), (0.22, 0.72, 0.32), (0.68, 0.24, 0.78)]
    for rz in (1.02, 1.32, 1.62, 1.92):
        for ci, cx in enumerate((-0.44, -0.22, 0.0, 0.22, 0.44)):
            sm = b.make_mat(f"Snack_{rz}_{ci}", snack_cols[(ci + int(rz * 3)) % len(snack_cols)], roughness=0.35)
            b.add_obj(bpy.ops.mesh.primitive_cube_add, f"Snack_{rz}_{ci}", sm,
                      loc=(vm_x - 0.08 + cx, vm_y - 0.665, rz), scale=(0.08, 0.025, 0.10))

    # Hero casually walking past and bumping machine at frame 24!
    hero = b.build_character("H4", (0.55, 1.5, 0), (0.06, 0.30, 0.78), (0.92, 0.94, 0.96), (0.12, 0.16, 0.24), smug=True)
    hero["root"].rotation_euler = (0, 0, math.pi * 0.95)
    hero["root"].location = (0.75, 2.5, 0)
    hero["root"].keyframe_insert("location", frame=1)
    hero["root"].location = (0.65, 1.4, 0)
    hero["root"].keyframe_insert("location", frame=24)
    hero["root"].location = (0.25, -0.6, 0)
    hero["root"].keyframe_insert("location", frame=72)
    # Casual elbow bump!
    hero["arms"]["R"].rotation_euler = (0.08, -0.10, 0)
    hero["arms"]["R"].keyframe_insert("rotation_euler", frame=18)
    hero["arms"]["R"].rotation_euler = (0.35, -0.58, 0)
    hero["arms"]["R"].keyframe_insert("rotation_euler", frame=24)
    hero["arms"]["R"].rotation_euler = (0.08, -0.10, 0)
    hero["arms"]["R"].keyframe_insert("rotation_euler", frame=34)

    # Stunned background student staring in disbelief
    kid = b.build_character("H4_Kid", (-1.85, 2.3, 0), (0.52, 0.54, 0.58), (0.9, 0.9, 0.9), (0.16, 0.18, 0.24))
    kid["root"].rotation_euler = (0, 0, -math.pi / 2 + 0.35)
    kid["arms"]["L"].rotation_euler = (0.10, 0.10, 0)
    kid["arms"]["L"].keyframe_insert("rotation_euler", frame=26)
    kid["arms"]["L"].rotation_euler = (2.1, 0.25, 0)
    kid["arms"]["R"].rotation_euler = (2.1, -0.25, 0)
    kid["arms"]["L"].keyframe_insert("rotation_euler", frame=38)
    kid["arms"]["R"].keyframe_insert("rotation_euler", frame=38)

    # 8 Colorful snacks erupting out of vending tray at frame 25!
    rng = random.Random(11)
    for i in range(8):
        col = snack_cols[i % len(snack_cols)]
        sn = b.add_obj(bpy.ops.mesh.primitive_cube_add, f"DropSnack_{i}",
                       b.make_mat(f"DS_{i}", col, roughness=0.32),
                       loc=(vm_x, vm_y - 0.55, -8.0), scale=(0.14, 0.05, 0.18))
        sn.location = (vm_x, vm_y - 0.55, -8.0)
        sn.keyframe_insert("location", frame=1)
        sn.keyframe_insert("location", frame=24)
        vx = rng.uniform(-0.85, 0.85)
        vy = rng.uniform(-1.6, -0.75)
        vz = rng.uniform(1.6, 3.0)
        t0 = 25 + (i % 4) * 3
        for st in range(0, 44, 5):
            tt = st / 24.0
            sn.location = (vm_x + vx * tt, vm_y - 0.65 + vy * tt, max(0.08, 0.52 + vz * tt - 4.9 * tt * tt))
            sn.rotation_euler = (tt * 7 + i, tt * 5, i * 0.5)
            sn.keyframe_insert("location", frame=min(72, t0 + st))
            sn.keyframe_insert("rotation_euler", frame=min(72, t0 + st))

    # Warm hallway lighting
    for nm, lc, en, col in [
        ("H4_Key", (0.2, -2.8, 3.8), 190, (1.0, 0.94, 0.82)),
        ("H4_Fill", (-2.2, 2.5, 3.5), 110, (0.78, 0.88, 1.0)),
    ]:
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.energy = en; ld.color = col; ld.size = 3.2
        lo = bpy.data.objects.new(nm, ld); lo.location = lc
        b.point_camera_at(lo, (0.5, 1.5, 1.2))
        bpy.context.collection.objects.link(lo)

# ------------------------------------------------------------------
# SHOT 5 (frames 73..144): Neon Arcade Golden Claw Machine (ox = 45)
# ------------------------------------------------------------------
def build_arcade():
    ox = 45.0
    m_floor = b.make_tile_mat("Arc_Floor", (0.10, 0.08, 0.18), (0.14, 0.09, 0.24), (0.35, 0.15, 0.52), scale=1.5, roughness=0.28)
    m_wall = b.make_mat("Arc_Wall", (0.09, 0.07, 0.16), roughness=0.65)
    m_gold = b.make_mat("Claw_Gold", (0.94, 0.72, 0.16), metallic=0.92, roughness=0.20,
                        emission=(0.95, 0.72, 0.14), emission_strength=0.45)
    m_pink = b.make_mat("Neon_Pink", (0.98, 0.16, 0.62), emission=(0.98, 0.16, 0.62), emission_strength=4.0)
    m_cyan = b.make_mat("Neon_Cyan", (0.12, 0.86, 1.0), emission=(0.12, 0.86, 1.0), emission_strength=4.0)
    m_dark = b.make_mat("Arc_Dark", (0.05, 0.06, 0.10), roughness=0.35)

    b.add_obj(bpy.ops.mesh.primitive_plane_add, "Arc_Floor", m_floor, loc=(ox, 0, 0), scale=(16, 16, 1))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "Arc_Back", m_wall, loc=(ox, 6.5, 2.8), scale=(9.0, 0.2, 2.8))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "Neon_Top1", m_pink, loc=(ox, 6.2, 4.3), scale=(8.0, 0.06, 0.07))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "Neon_Top2", m_cyan, loc=(ox, 6.2, 4.0), scale=(8.0, 0.06, 0.07))

    # Background arcade cabinets
    for cx, nm in [(ox - 4.2, m_pink), (ox - 2.6, m_cyan), (ox + 3.4, m_pink), (ox + 5.0, m_cyan)]:
        b.add_obj(bpy.ops.mesh.primitive_cube_add, f"Cab_{cx}", m_dark, loc=(cx, 4.6, 1.2), scale=(0.65, 0.55, 1.2))
        b.add_obj(bpy.ops.mesh.primitive_cube_add, f"CabScr_{cx}", nm, loc=(cx, 4.02, 1.55), scale=(0.48, 0.04, 0.36))

    # Hero GOLDEN CLAW MACHINE!
    mx, my = ox - 0.55, 1.2
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "CM_Base", m_gold, loc=(mx, my, 0.65), scale=(1.15, 0.85, 0.65))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "CM_Top", m_gold, loc=(mx, my, 2.95), scale=(1.18, 0.88, 0.22))
    # Four golden corner pillars around glass bay
    for px in (-1.04, 1.04):
        for py in (-0.74, 0.74):
            b.add_obj(bpy.ops.mesh.primitive_cube_add, f"CM_P_{px}_{py}", m_gold,
                      loc=(mx + px, my + py, 2.0), scale=(0.10, 0.10, 0.80))
    # Interior glowing floor + prize chute
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "CM_Chute", m_dark, loc=(mx, my - 0.86, 0.52), scale=(0.56, 0.08, 0.32))
    # Joystick!
    b.add_obj(bpy.ops.mesh.primitive_cylinder_add, "CM_JoyStick", m_dark, loc=(mx + 0.65, my - 0.92, 1.24), scale=(0.03, 0.03, 0.14))
    b.add_obj(bpy.ops.mesh.primitive_uv_sphere_add, "CM_JoyBall",
              b.make_mat("JoyRed", (0.95, 0.12, 0.16), emission=(0.95, 0.12, 0.16), emission_strength=1.2),
              loc=(mx + 0.65, my - 0.92, 1.40), scale=(0.08, 0.08, 0.08), smooth=True)

    # Claw descending!
    claw = b.make_empty("CM_Claw", (mx, my - 0.1, 2.55))
    cable = b.add_obj(bpy.ops.mesh.primitive_cylinder_add, "CM_Cable", m_dark, loc=(0, 0, 0.45), scale=(0.02, 0.02, 0.45))
    cable.parent = claw
    hub = b.add_obj(bpy.ops.mesh.primitive_uv_sphere_add, "CM_Hub", m_gold, loc=(0, 0, 0), scale=(0.12, 0.12, 0.09), smooth=True)
    hub.parent = claw
    for ang in (0, 2.094, 4.188):
        pr = b.add_obj(bpy.ops.mesh.primitive_cylinder_add, f"Prong_{ang}", m_gold,
                       loc=(math.cos(ang) * 0.16, math.sin(ang) * 0.16, -0.18),
                       rot=(math.sin(ang) * 0.45, -math.cos(ang) * 0.45, 0), scale=(0.025, 0.025, 0.22))
        pr.parent = claw
    claw.location = (mx, my - 0.1, 2.55); claw.keyframe_insert("location", frame=73)
    claw.location = (mx, my - 0.1, 1.72); claw.keyframe_insert("location", frame=96)
    claw.location = (mx, my - 0.1, 2.48); claw.keyframe_insert("location", frame=115)

    # Pile of cute colorful plushies + brass oven timer inside, erupting at frame 108!
    pcols = [(0.98, 0.42, 0.62), (0.25, 0.82, 0.56), (0.34, 0.62, 0.98), (0.98, 0.78, 0.22), (0.72, 0.36, 0.96)]
    rng = random.Random(33)
    for i in range(14):
        pm = b.make_mat(f"Plush_{i}", pcols[i % len(pcols)], roughness=0.82)
        pl = b.add_obj(bpy.ops.mesh.primitive_uv_sphere_add, f"Plush_{i}", pm,
                       loc=(mx + rng.uniform(-0.7, 0.7), my + rng.uniform(-0.4, 0.3), 1.48 + (i % 2) * 0.22),
                       scale=(0.20, 0.19, 0.21), smooth=True, segments=14, ring_count=10)
        if i >= 5:
            pl.keyframe_insert("location", frame=73)
            pl.keyframe_insert("location", frame=106)
            vx = rng.uniform(-1.3, 1.3)
            vy = rng.uniform(-2.0, -1.0)
            vz = rng.uniform(1.8, 3.2)
            t0 = 107 + (i % 4) * 2
            for st in range(0, 36, 6):
                tt = st / 24.0
                pl.location = (mx + vx * tt, my - 0.86 + vy * tt, max(0.18, 0.62 + vz * tt - 4.9 * tt * tt))
                pl.keyframe_insert("location", frame=min(144, t0 + st))

    # Hero operating joystick smugly + stunned manager with broom
    hero = b.build_character("H5", (ox + 1.05, 0.05, 0), (0.06, 0.30, 0.78), (0.92, 0.94, 0.96), (0.12, 0.16, 0.24), smug=True)
    hero["root"].rotation_euler = (0, 0, math.pi * 0.65)
    hero["arms"]["R"].rotation_euler = (1.15, -0.15, 0)
    hero["arms"]["R"].keyframe_insert("rotation_euler", frame=73)
    hero["arms"]["R"].rotation_euler = (1.35, -0.25, 0)
    hero["arms"]["R"].keyframe_insert("rotation_euler", frame=96)

    mgr = b.build_character("H5_Mgr", (ox + 2.85, 2.2, 0), (0.92, 0.92, 0.95), (0.92, 0.92, 0.95), (0.20, 0.22, 0.28))
    mgr["root"].rotation_euler = (0, 0, math.pi * 0.72)
    mgr["arms"]["L"].rotation_euler = (1.9, 0.2, 0)
    mgr["arms"]["R"].rotation_euler = (1.9, -0.2, 0)

    # Arcade key & golden glow lights
    for nm, lc, en, col in [
        ("Arc_Gold", (mx, my - 2.2, 3.0), 220, (1.0, 0.82, 0.42)),
        ("Arc_Pink", (ox + 3.0, -2.5, 3.4), 170, (1.0, 0.38, 0.76)),
        ("Arc_Cyan", (ox - 3.0, -2.0, 3.2), 140, (0.28, 0.84, 1.0)),
    ]:
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.energy = en; ld.color = col; ld.size = 2.6
        lo = bpy.data.objects.new(nm, ld); lo.location = lc
        b.point_camera_at(lo, (ox + 0.2, 1.0, 1.5))
        bpy.context.collection.objects.link(lo)

# ------------------------------------------------------------------
# SHOT 6 (frames 145..216): Sloped Alley Ramp Linen-Bin Rescue! (ox = 90)
# ------------------------------------------------------------------
def build_climax():
    ox = 90.0
    m_brick = b.make_mat("Alley_Brick", (0.56, 0.28, 0.20), roughness=0.86)
    m_yellow = b.make_mat("Ramp_Yellow", (0.94, 0.72, 0.14), roughness=0.52)
    m_road = b.make_mat("Asphalt", (0.16, 0.17, 0.20), roughness=0.85)
    m_white = b.make_mat("Stripe_White", (0.92, 0.92, 0.94), roughness=0.65)
    m_linen = b.make_mat("Linen_Fluff", (0.95, 0.96, 0.98), roughness=0.88)
    m_bin = b.make_mat("Bin_Blue", (0.24, 0.44, 0.68), metallic=0.45, roughness=0.35)
    m_tart = b.make_mat("Tart_Gold", (0.92, 0.62, 0.14), roughness=0.42)
    m_cherry = b.make_mat("Cherry_Red", (0.92, 0.10, 0.14), roughness=0.18)

    # Sloped yellow ramp running downhill along +Y toward crosswalk!
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "Ramp", m_yellow,
              loc=(ox, 0.0, 0.85), rot=(-0.22, 0, 0), scale=(2.8, 7.5, 0.18))
    b.add_obj(bpy.ops.mesh.primitive_plane_add, "Road_Bottom", m_road, loc=(ox, 9.5, -0.78), scale=(12, 8, 1))
    for sx in (-2.0, -0.65, 0.65, 2.0):
        b.add_obj(bpy.ops.mesh.primitive_cube_add, f"CW_{sx}", m_white, loc=(ox + sx, 7.2, -0.75), scale=(0.45, 1.35, 0.02))
    # Brick alley walls flanking ramp
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "Wall_L", m_brick, loc=(ox - 3.0, -0.5, 3.0), scale=(0.4, 7.2, 3.8))
    b.add_obj(bpy.ops.mesh.primitive_cube_add, "Wall_R", m_brick, loc=(ox + 3.0, -0.5, 3.0), scale=(0.4, 7.2, 3.8))

    # Rolling fluffy white linen bin speeding downhill!
    bin_root = b.make_empty("Linen_Bin_Root", (ox, -4.5, 2.35))
    body = b.add_obj(bpy.ops.mesh.primitive_cube_add, "Bin_Body", m_bin, loc=(0, 0, 0.52), scale=(0.92, 1.15, 0.48))
    body.parent = bin_root
    for oxp, oyp, sc in [(-0.4, -0.3, (0.58, 0.55, 0.34)), (0.4, 0.2, (0.62, 0.58, 0.38)), (0, 0.0, (0.72, 0.72, 0.40))]:
        fl = b.add_obj(bpy.ops.mesh.primitive_uv_sphere_add, f"Fluff_{oxp}", m_linen,
                       loc=(oxp, oyp, 1.04), scale=sc, smooth=True, segments=16, ring_count=10)
        fl.parent = bin_root
    for wx in (-0.75, 0.75):
        for wy in (-0.85, 0.85):
            wh = b.add_obj(bpy.ops.mesh.primitive_cylinder_add, f"Wh_{wx}_{wy}", m_road,
                           loc=(wx, wy, 0.14), rot=(0, math.pi / 2, 0), scale=(0.14, 0.14, 0.06))
            wh.parent = bin_root

    # Hero crouched heroically inside/launching off fluffy bin holding tray of 6 golden tarts!
    hero = b.build_character("H6", (0, -0.1, 0.65), (0.06, 0.30, 0.78), (0.92, 0.94, 0.96), (0.12, 0.16, 0.24))
    hero["root"].parent = bin_root
    hero["arms"]["L"].rotation_euler = (1.55, 0.2, 0)
    hero["arms"]["R"].rotation_euler = (1.55, -0.2, 0)

    # Golden Tart Tray balanced overhead!
    tray = b.make_empty("Tart_Tray", (0, 0.78, 1.85))
    tray.parent = bin_root
    tp = b.add_obj(bpy.ops.mesh.primitive_cube_add, "Tray_Plate", b.make_mat("Silver", (0.85, 0.86, 0.90), metallic=0.85, roughness=0.25),
                   loc=(0, 0, 0), scale=(0.55, 0.36, 0.03))
    tp.parent = tray
    for tx in (-0.30, 0.0, 0.30):
        for ty in (-0.14, 0.14):
            t_obj = b.add_obj(bpy.ops.mesh.primitive_cylinder_add, f"Tart_{tx}_{ty}", m_tart,
                              loc=(tx, ty, 0.08), scale=(0.12, 0.12, 0.06), smooth=True, vertices=16)
            t_obj.parent = tray
            ch_obj = b.add_obj(bpy.ops.mesh.primitive_uv_sphere_add, f"Cher_{tx}_{ty}", m_cherry,
                               loc=(tx, ty, 0.15), scale=(0.038, 0.038, 0.038), smooth=True)
            ch_obj.parent = tray

    # Animate downhill turbo rocket slide!
    for fr, py in [(145, -4.6), (175, -0.6), (200, 3.0), (216, 5.4)]:
        pz = 0.85 - math.tan(0.22) * py + 0.18
        bin_root.location = (ox, py, pz)
        bin_root.rotation_euler = (-0.22, math.sin(fr * 0.45) * 0.04, 0)
        bin_root.keyframe_insert("location", frame=fr)
        bin_root.keyframe_insert("rotation_euler", frame=fr)

    # Toby waiting nervously near bottom curb!
    toby = b.build_character("H6_Toby", (ox + 1.55, 6.2, -0.78), (0.95, 0.78, 0.12), (0.14, 0.42, 0.88), (0.16, 0.18, 0.24))
    toby["root"].scale = (0.76, 0.76, 0.76)
    toby["root"].rotation_euler = (0, 0, math.pi * 0.85)
    toby["arms"]["L"].rotation_euler = (2.1, 0.2, 0)
    toby["arms"]["R"].rotation_euler = (2.1, -0.2, 0)

    # Sunny afternoon directional sun
    sun_d = bpy.data.lights.new("Sun_P2", type="SUN")
    sun_d.energy = 2.6; sun_d.color = (1.0, 0.92, 0.78)
    sun = bpy.data.objects.new("Sun_P2", sun_d)
    sun.rotation_euler = (0.72, 0.24, -0.62)
    bpy.context.collection.objects.link(sun)

def build_cam_p2(scene):
    cam_d = bpy.data.cameras.new("CamP2")
    cam = bpy.data.objects.new("CamP2", cam_d)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    # Shot 4: Wide hallway vending machine + lockers + stunned kid (1..72)
    b.key_cam(cam, 1,  (-2.6, -4.8, 2.05), (0.6, 1.6, 1.30), lens=28)
    b.key_cam(cam, 28, (-1.8, -4.4, 1.85), (0.9, 1.5, 1.15), lens=28)
    b.key_cam(cam, 72, (-1.2, -4.6, 1.75), (0.7, 1.3, 1.05), lens=28)

    # Shot 5: Arcade golden claw machine orbit (full crown visible!) (73..144)
    ox = 45.0
    b.key_cam(cam, 73,  (ox + 3.0, -4.6, 2.15), (ox + 0.0, 1.1, 1.62), lens=28)
    b.key_cam(cam, 108, (ox + 1.4, -4.9, 1.95), (ox + 0.0, 1.0, 1.50), lens=28)
    b.key_cam(cam, 144, (ox - 0.8, -4.9, 1.85), (ox + 0.3, 0.9, 1.42), lens=28)

    # Shot 6: Heroic high-wide side tracking camera chasing downhill linen bin + tart tray! (145..216)
    ox6 = 90.0
    b.key_cam(cam, 145, (ox6 + 2.3, 1.8, 4.8), (ox6, -4.4, 2.6), lens=24)
    b.key_cam(cam, 180, (ox6 + 2.4, 6.2, 4.0), (ox6, 0.4, 2.0), lens=24)
    b.key_cam(cam, 216, (ox6 + 2.5, 10.6, 3.1), (ox6 + 0.3, 5.2, 1.2), lens=24)

    act = cam.animation_data.action
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            if kp.co[0] in (72, 144):
                kp.interpolation = "CONSTANT"

    # World background shift (bright hall -> dark neon arcade -> bright sunny alley)
    bg = b.set_world_color(scene, (0.45, 0.48, 0.52), 0.5)
    bg.inputs["Color"].keyframe_insert("default_value", frame=72)
    bg.inputs["Color"].default_value = (0.04, 0.03, 0.09, 1.0)
    bg.inputs["Color"].keyframe_insert("default_value", frame=73)
    bg.inputs["Color"].keyframe_insert("default_value", frame=144)
    bg.inputs["Color"].default_value = (0.30, 0.58, 0.94, 1.0)
    bg.inputs["Color"].keyframe_insert("default_value", frame=145)

def main():
    scene = reset_p2()
    build_hallway()
    build_arcade()
    build_climax()
    build_cam_p2(scene)

    if TEST_ONLY:
        for fr in (38, 118, 192):
            scene.frame_set(fr)
            scene.render.filepath = str(OUT_DIR / f"p2_test_f{fr}.png")
            bpy.ops.render.render(write_still=True)
            print("Saved p2 test frame", fr)
    else:
        scene.frame_step = 2
        bpy.ops.render.render(animation=True)
        print("PART2_DONE")

if __name__ == "__main__":
    main()
