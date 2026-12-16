"""Make a self-contained, in-place swimmer from the final Cycles shot."""
from pathlib import Path
import math
import sys

import bpy
from mathutils import Vector

dest = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
assert dest != Path(bpy.data.filepath).resolve()
scene = bpy.context.scene
orca = scene.objects['Lead']
assert orca.data.shape_keys and not orca.data.shape_keys.use_relative
# Keep the animated shape keys, remove the world trajectory and visibility gates.
orca.animation_data_clear()
orca.name = 'Orca'
orca.location = (0, 0, 0)
orca.rotation_mode = 'XYZ'
orca.rotation_euler = (math.pi / 2, 0, 0)
orca.scale = (1, 1, 1)
orca.hide_render = orca.hide_viewport = False
orca.asset_mark()
orca.asset_data.description = 'Orca swimming in place along +X. Play frames 82 to 384 at 24 fps.'
orca.asset_data.author = 'AnyWater / Innerscene'
# Keep pigment, bump and roughness. The receiving scene supplies light and fog.
for mat in orca.data.materials:
    tree = mat.node_tree
    bs = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    output = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
    output.location = (540, 200)
    tree.links.new(bs.outputs[0], output.inputs[0])
    for link in list(bs.inputs['Emission Strength'].links):
        tree.links.remove(link)
    bs.inputs['Emission Strength'].default_value = 0
    keep = {output}
    pending = [output]
    while pending:
        for socket in pending.pop().inputs:
            for link in socket.links:
                if link.from_node not in keep:
                    keep.add(link.from_node)
                    pending.append(link.from_node)
    for node in list(tree.nodes):
        if node not in keep:
            tree.nodes.remove(node)
        elif node.type == 'TEX_IMAGE':
            assert node.image.packed_file
            node.image.filepath_raw = '//packed/pigment-roughness-height.png'

# Use a fresh scene so Append > Object > Orca works without any ocean data.
studio = bpy.data.scenes.new('Orca swim')
bpy.context.window.scene = studio
studio.collection.objects.link(orca)
bpy.data.scenes.remove(scene)
studio.frame_start, studio.frame_end = 82, 384
studio.render.fps = 24
studio.render.engine = 'CYCLES'
studio.cycles.samples = 16
studio.cycles.use_denoising = True
studio.cycles.denoiser = 'OPENIMAGEDENOISE'
studio.world = bpy.data.worlds.new('Soft fill')
studio.world.color = (.045, .105, .145)
rig = bpy.data.collections.new('Preview camera and lights')
studio.collection.children.link(rig)

def place(data, position):
    obj = bpy.data.objects.new(data.name, data)
    rig.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector((0, 0, .1)) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    return obj

studio.camera = place(bpy.data.cameras.new('Profile'), (5.5, -12, 2.7))
studio.camera.data.lens = 54
for name, pos, energy, color in [
    ('Key', (3, -4, 6), 920, (.86, .96, 1.0)),
    ('Rim', (-2, 4, 4), 1550, (.45, .85, 1.0)),
    ('Fill', (1, -3, -3), 260, (.72, .88, 1.0))
]:
    lamp = bpy.data.lights.new(name, 'AREA')
    lamp.energy, lamp.color, lamp.size = energy, color, 5
    place(lamp, pos)
studio.frame_set(256)
bpy.context.view_layer.objects.active = orca
orca.select_set(True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.region_3d.view_perspective = 'CAMERA'
            space.overlay.show_overlays = False
            space.shading.type = 'SOLID'
            space.shading.color_type = 'TEXTURE'
bpy.data.orphans_purge(do_recursive=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(dest), relative_remap=False, compress=True)
