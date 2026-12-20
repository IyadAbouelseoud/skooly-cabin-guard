"""Build and render the CabinGuard "digital twin" cabin in Blender, from the same zones.json the app uses.

Headless (no Blender UI needed):
    blender -b -P blender/build_cabin.py -- --scenario person_3B
    blender -b -P blender/build_cabin.py -- --scenario hidden_seat --engine CYCLES --samples 64
    blender -b -P blender/build_cabin.py -- --scenario empty --turntable 120      # frames for a video
    python blender/build_cabin.py --scenario person_3B    # if the `bpy` pip module is installed

Outputs (all SYNTHETIC illustrations, never evidence of detection performance):
    media/renders/cabin_<scenario>.png      hero image for README, slides and Project Hub
    media/blender/cabin_<scenario>.blend    editable scene
    media/blender/cabin_<scenario>.glb      (with --glb) for a web 3D viewer
    media/renders/turntable_<scenario>/     (with --turntable N) PNG frames; make a clip with
        ffmpeg -framerate 30 -i media/renders/turntable_person_3B/%04d.png -pix_fmt yuv420p media/renders/turntable.mp4

The mannequin is deliberately abstract: no face, no identity, no real child.
Tested with Blender 5.3 (bpy module). Uses only stable bpy operators.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

# Status colours match assets/style.css so renders, dashboard and slides look like one product.
COLOURS = {
    "person": (0.86, 0.15, 0.15),
    "uncertain": (0.85, 0.55, 0.05),
    "clear": (0.05, 0.70, 0.65),
    "not_visible": (0.35, 0.37, 0.42),
    "unknown": (0.55, 0.58, 0.63),
}
SEAT_PITCH, SEAT_W, AISLE_W, ROW0_Y = 0.85, 0.48, 0.55, 1.2


def args_from_cli() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", default="person_3B", help="simulator scenario name, see python/cabinguard/sim/scenarios.py")
    ap.add_argument("--zones", default=str(ROOT / "config" / "zones.json"))
    ap.add_argument("--engine", default="CYCLES", choices=["CYCLES", "BLENDER_EEVEE"],
                    help="CYCLES works headless on any machine; EEVEE is faster but needs a GPU/display")
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--res", default="1920x1080")
    ap.add_argument("--turntable", type=int, default=0, help="render N frames orbiting the cabin")
    ap.add_argument("--glb", action="store_true", help="also export a .glb for a web viewer")
    ap.add_argument("--no-render", action="store_true", help="build and save the .blend only")
    return ap.parse_args(argv)


def zone_states(scenario_name: str, zone_ids: list[str]) -> tuple[dict[str, str], str]:
    """Colour each zone the way the dashboard would after this scenario."""
    from cabinguard.sim.scenarios import get
    sc = get(scenario_name)
    states = {}
    for z in zone_ids:
        if z in sc.people:
            states[z] = "person" if sc.people[z] >= 0.55 else "uncertain"
        elif z in sc.hidden_zones:
            states[z] = "not_visible"
        elif sc.expected in ("FAULT",):
            states[z] = "unknown"
        else:
            states[z] = "clear"
    return states, sc.expected


# ----------------------------------------------------------------------------- helpers
def material(name: str, rgb, emission: float = 0.0, alpha: float = 1.0, rough: float = 0.6, metal: float = 0.0):
    m = bpy.data.materials.new(name)
    if hasattr(m, "use_nodes") and not m.use_nodes:
        m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
    return m


def box(name, loc, size, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = bevel, 3
    o.data.materials.append(mat)
    return o


def cyl(name, loc, r, depth, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=32)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def sphere(name, loc, r, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def label(text, loc, size, mat, rot=(0, 0, 0)):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.active_object
    o.data.body = text
    o.data.size = size
    o.data.align_x, o.data.align_y = "CENTER", "CENTER"
    o.data.extrude = 0.004
    o.data.materials.append(mat)
    return o


def seat_xy(zone_id: str) -> tuple[float, float]:
    row, side = int(zone_id[0]), zone_id[1]
    x = -(AISLE_W / 2 + SEAT_W / 2) if side == "A" else (AISLE_W / 2 + SEAT_W / 2)
    return x, ROW0_Y + (row - 1) * SEAT_PITCH


# ----------------------------------------------------------------------------- scene
def build(states: dict[str, str], verdict: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    length = ROW0_Y + 3 * SEAT_PITCH + 0.6
    width = 2 * SEAT_W + AISLE_W + 0.3

    m_floor = material("floor", (0.10, 0.11, 0.14), rough=0.8)
    m_wall = material("wall", (0.82, 0.84, 0.88), rough=0.5)
    m_trim = material("trim", (0.95, 0.75, 0.10), rough=0.4)  # school-bus yellow
    m_seat = material("seat", (0.12, 0.25, 0.55), rough=0.7)
    m_frame = material("frame", (0.6, 0.62, 0.66), metal=0.8, rough=0.3)
    m_dark = material("device", (0.05, 0.06, 0.08), rough=0.3)
    m_text = material("text", (1, 1, 1), emission=2.0)
    m_mannequin = material("mannequin", (0.75, 0.72, 0.68), rough=0.5)

    # Shell: floor, two side walls, back wall, roof rails (roof left open for the view).
    box("floor", (0, length / 2, -0.02), (width + 0.2, length, 0.04), m_floor)
    box("aisle_strip", (0, length / 2, 0.002), (AISLE_W * 0.6, length - 0.2, 0.004), material("aisle", (0.2, 0.22, 0.28)))
    for sx in (-1, 1):
        box(f"wall_{sx}", (sx * (width / 2 + 0.05), length / 2, 0.25), (0.06, length, 0.5), m_wall)
        box(f"window_band_{sx}", (sx * (width / 2 + 0.05), length / 2, 0.8), (0.03, length, 0.6),
            material(f"glass_{sx}", (0.55, 0.75, 0.95), emission=0.05, alpha=0.12, rough=0.05))
        box(f"trim_{sx}", (sx * (width / 2 + 0.05), length / 2, 0.51), (0.08, length, 0.03), m_trim)
        box(f"rail_{sx}", (sx * (width / 2 + 0.05), length / 2, 1.12), (0.08, length, 0.04), m_trim)
    box("back_wall", (0, length + 0.03, 0.55), (width + 0.2, 0.06, 1.1), m_wall)

    # Seats and zone pads.
    for zid, state in states.items():
        col = COLOURS[state]
        pad = material(f"zone_{zid}", col, emission=1.6 if state != "not_visible" else 0.2, alpha=0.85)
        if zid == "AISLE":
            box("zone_AISLE", (0, ROW0_Y + SEAT_PITCH, 0.008), (AISLE_W * 0.9, 3 * SEAT_PITCH, 0.01), pad)
            label("AISLE", (0, ROW0_Y - 0.35, 0.02), 0.12, m_text, rot=(0, 0, 0))
            continue
        x, y = seat_xy(zid)
        box(f"pad_{zid}", (x, y, 0.006), (SEAT_W + 0.06, SEAT_PITCH - 0.1, 0.008), pad)
        box(f"seat_{zid}", (x, y + 0.05, 0.42), (SEAT_W, 0.42, 0.10), m_seat, bevel=0.02)
        box(f"back_{zid}", (x, y + 0.26, 0.72), (SEAT_W, 0.08, 0.55), m_seat, bevel=0.02)
        cyl(f"leg_{zid}", (x, y + 0.05, 0.2), 0.025, 0.4, m_frame)
        label(zid, (x, y - 0.18, 0.02), 0.14, m_text)
        if state == "not_visible":  # blind-zone marker: a grey shroud over the seat
            box(f"shroud_{zid}", (x, y + 0.05, 0.6), (SEAT_W + 0.04, 0.5, 0.5),
                material(f"shroud_{zid}", COLOURS["not_visible"], alpha=0.55))

    # Abstract seated mannequin in every "person" or "uncertain" zone.
    for zid, state in states.items():
        if state not in ("person", "uncertain") or zid == "AISLE":
            continue
        x, y = seat_xy(zid)
        cyl(f"torso_{zid}", (x, y + 0.14, 0.68), 0.12, 0.42, m_mannequin)
        sphere(f"head_{zid}", (x, y + 0.13, 0.99), 0.1, m_mannequin)
        for dx in (-0.07, 0.07):
            cyl(f"thigh_{zid}_{dx}", (x + dx, y - 0.04, 0.5), 0.05, 0.34, m_mannequin, rot=(math.radians(90), 0, 0))
            cyl(f"shin_{zid}_{dx}", (x + dx, y - 0.2, 0.25), 0.045, 0.42, m_mannequin)
        glow = material(f"halo_{zid}", COLOURS[state], emission=6.0, alpha=0.25)
        cyl(f"halo_{zid}", (x, y + 0.1, 0.62), 0.32, 1.0, glow)
    if states.get("AISLE") in ("person", "uncertain"):
        y = ROW0_Y + SEAT_PITCH
        cyl("lying_torso", (0, y, 0.12), 0.12, 0.7, m_mannequin, rot=(math.radians(90), 0, 0))
        sphere("lying_head", (0, y - 0.45, 0.12), 0.1, m_mannequin)

    # The device: UNO Q box + USB camera at the front, ceiling height, looking back.
    cam_loc = (0, 0.15, 1.05)
    box("uno_q_enclosure", (0.25, 0.1, 1.0), (0.22, 0.12, 0.06), m_dark, bevel=0.01)
    box("usb_camera", cam_loc, (0.1, 0.06, 0.05), m_dark, bevel=0.01)
    led = "person" if verdict == "URGENT" else "clear" if verdict == "CLEAR_CANDIDATE" else "uncertain"
    sphere("status_led", (0.25, 0.03, 1.0), 0.025, material("led", COLOURS[led], emission=20))

    # Camera field of view (pyramid) and ToF beam to seat 1A.
    view_len = length - 0.25
    tilt = math.radians(80)  # axis 10 degrees below horizontal, pointing to the back of the bus
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.15, radius2=0.0, depth=view_len, location=(0, 0, 0))
    fov = bpy.context.active_object
    fov.name = "camera_fov"
    fov.rotation_euler = (0, 0, math.radians(45))  # square base edges parallel to the walls
    bpy.ops.object.transform_apply(rotation=True)
    fov.rotation_euler = (tilt, 0, 0)  # apex (local +Z) now points to the front, at the camera
    axis = (0.0, -math.sin(tilt), math.cos(tilt))
    fov.location = (cam_loc[0] - axis[0] * view_len / 2, cam_loc[1] - axis[1] * view_len / 2,
                    cam_loc[2] - axis[2] * view_len / 2)
    fov.data.materials.append(material("fov", (0.25, 0.55, 1.0), emission=1.2, alpha=0.14, rough=0.1))
    x1a, y1a = seat_xy("1A")
    tof_from = Vector((-0.2, 0.12, 1.0))  # Modulino Distance next to the camera, aimed at seat 1A
    tof_to = Vector((x1a, y1a + 0.05, 0.6))
    d = tof_to - tof_from
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.14, radius2=0.01, depth=d.length, location=(tof_from + tof_to) / 2)
    tof = bpy.context.active_object
    tof.name = "tof_beam"
    tof.rotation_mode = "QUATERNION"
    tof.rotation_quaternion = (-d).to_track_quat("Z", "Y")  # narrow end (+Z) at the sensor
    tof.data.materials.append(material("tof", (0.95, 0.85, 0.2), emission=1.5, alpha=0.18))

    # Verdict banner floating above the back wall.
    banner = {"URGENT": "URGENT: CHECK SEAT", "RECHECK": "RECHECK: WALK THE AISLE",
              "CLEAR_CANDIDATE": "CLEAR CANDIDATE: CONFIRM BY HAND", "FAULT": "FAULT: SYSTEM CANNOT SEE"}[verdict]
    bcol = {"URGENT": "person", "RECHECK": "uncertain", "CLEAR_CANDIDATE": "clear", "FAULT": "not_visible"}[verdict]
    label(banner, (0, length + 0.01, 1.35), 0.16, material("banner", COLOURS[bcol], emission=8), rot=(math.radians(90), 0, 0))

    # Lights, world and camera.
    bpy.ops.object.light_add(type="AREA", location=(0, length / 2, 3.2))
    key = bpy.context.active_object
    key.data.energy, key.data.size = 450, 3.0
    bpy.ops.object.light_add(type="AREA", location=(-2.5, -1.5, 2.2), rotation=(math.radians(60), 0, math.radians(-60)))
    fill = bpy.context.active_object
    fill.data.energy, fill.data.size = 180, 2.0
    world = bpy.data.worlds.new("world")
    if not world.use_nodes:
        world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.025, 0.04, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    scene.world = world

    target = bpy.data.objects.new("target", None)
    target.location = (0, length / 2 + 0.1, 0.4)
    scene.collection.objects.link(target)
    cam_data = bpy.data.cameras.new("render_cam")
    cam_data.lens = 30
    cam = bpy.data.objects.new("render_cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (2.1, -1.7, 3.6)
    track = cam.constraints.new("TRACK_TO")
    track.target, track.track_axis, track.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
    scene.camera = cam


def configure(scene, a) -> None:
    scene.render.engine = a.engine
    w, h = (int(v) for v in a.res.lower().split("x"))
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in
                                                           scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    if a.engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = a.samples
        scene.cycles.use_denoising = True


def orbit(scene, frames: int, out_dir: Path) -> None:
    cam = scene.camera
    target = bpy.data.objects["target"]
    r = math.dist((cam.location.x, cam.location.y), (target.location.x, target.location.y))
    out_dir.mkdir(parents=True, exist_ok=True)
    for i in range(frames):
        ang = -math.pi / 2 + 0.95 + 2 * math.pi * i / frames
        cam.location = (target.location.x + r * math.cos(ang), target.location.y + r * math.sin(ang), cam.location.z)
        scene.render.filepath = str(out_dir / f"{i:04d}.png")
        bpy.ops.render.render(write_still=True)


def main() -> None:
    a = args_from_cli()
    zones = json.loads(Path(a.zones).read_text(encoding="utf-8"))
    ids = [z["id"] for z in zones["zones"]]
    states, verdict = zone_states(a.scenario, ids)
    build(states, verdict)
    scene = bpy.context.scene
    configure(scene, a)
    blend_dir, render_dir = ROOT / "media" / "blender", ROOT / "media" / "renders"
    blend_dir.mkdir(parents=True, exist_ok=True)
    render_dir.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_dir / f"cabin_{a.scenario}.blend"))
    if a.glb:
        bpy.ops.export_scene.gltf(filepath=str(blend_dir / f"cabin_{a.scenario}.glb"), export_format="GLB")
    if a.no_render:
        return
    if a.turntable:
        orbit(scene, a.turntable, render_dir / f"turntable_{a.scenario}")
    else:
        scene.render.filepath = str(render_dir / f"cabin_{a.scenario}.png")
        bpy.ops.render.render(write_still=True)
    print(f"done: {a.scenario} -> {verdict}")


if __name__ == "__main__":
    main()
