"""Photo renders of the ArtNet Node case from out/artnet-node-case_<board>.glb (Blender, Cycles):
   /Applications/Blender.app/Contents/MacOS/Blender -b -P case/render.py
Writes out/render-*.jpg. Run after build_case.py."""
import bpy, json, math, sys
from mathutils import Vector
from pathlib import Path
OUT = Path(__file__).resolve().parent / "out"
V = "_v" + json.loads((OUT / "case.json").read_text())["version"]
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; S.render.engine = "CYCLES"; S.cycles.samples = 96; S.cycles.use_denoising = True
S.render.resolution_x, S.render.resolution_y = 1600, 1000; S.render.image_settings.file_format = "JPEG"; S.render.image_settings.quality = 88
S.view_settings.view_transform = "AgX"
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.42, .40, .37, 1); bg.inputs[1].default_value = .55
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -.0002)); g = bpy.context.object
m = bpy.data.materials.new("ground"); m.use_nodes = True
b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.30, .27, .24, 1); b.inputs["Roughness"].default_value = .8
g.data.materials.append(m)
def light(loc, size, power):
    l = bpy.data.lights.new("a", "AREA"); l.size = size; l.energy = power
    o = bpy.data.objects.new("a", l); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, 0, .02)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light((.25, -.35, .45), .3, 9); light((-.4, .1, .35), .4, 6); light((.1, .45, .25), .3, 5)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.lens = 70; cam.data.clip_start = .01
def load(k):
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Plane"]: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.import_scene.gltf(filepath=str(OUT / f"artnet-node-case_{k}{V}.glb"))
    return {o.name.split(".")[0]: o for o in bpy.data.objects if o.type == "MESH" and o.name != "Plane"}
def shot(name, pos, look=(0, 0, .018)):
    cam.location = pos; cam.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    S.render.filepath = str(OUT / f"render-{name}{V}.jpg"); bpy.ops.render.render(write_still=True)
for k in ("wt32", "p4"):
    o = load(k)
    if k == "wt32":
        shot("dmx-end", (.25, -.20, .17)); shot("network-end", (-.26, -.20, .16))
    o["case_lid"].hide_render = o["screws"].hide_render = True
    shot(f"inside-{k}", (-.07, -.21, .26), (0, 0, .010))
    if k == "wt32":
        o["case_lid"].hide_render = False; o["case_lid"].location.z += .055; shot("exploded", (-.32, -.29, .25), (0, 0, .045))
        for n, x in o.items(): x.hide_render = n != "case_body"
        shot("body", (-.11, -.20, .29), (0, 0, .015))
for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Plane"]: bpy.data.objects.remove(o, do_unlink=True)
for i, k in enumerate(("wt32", "p4")):                       # the two mounts side by side
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(OUT / f"artnet-node-case_{k}{V}.glb"))
    for o in [o for o in bpy.data.objects if o not in old]:
        if o.type != "MESH": continue
        if o.name.split(".")[0] != "mount": o.hide_render = True
        else: o.location.y += (.5 - i) * .036; o.location.z -= .0024
shot("mounts", (-.17, -.19, .21), (-.010, -.011, .008))
