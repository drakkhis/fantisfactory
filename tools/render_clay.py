# blender -b --python tools/render_clay.py -- <fbx> <out.png>
import bpy, sys, math, mathutils
import io_scene_fbx.import_fbx as _ifbx  # skip blendshapes: Blender can't read in-between shapes and we don't need them
_ifbx.blen_read_shapes = lambda *a, **k: {}
import mathutils as _mu
class _AS(dict):
    def __missing__(self, k): return (_mu.Matrix(), None)  # Blender KeyError workaround for skinned meshes bound to a missing armature root
_oi = _ifbx.FbxImportHelperNode.__init__
def _ni(self,*a,**k):
    _oi(self,*a,**k); self.armature_setup=_AS()
_ifbx.FbxImportHelperNode.__init__=_ni
fbx,out=sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
mn=mathutils.Vector((1e9,)*3); mx=mathutils.Vector((-1e9,)*3)
for o in bpy.data.objects:
    if o.type=='MESH':
        for c in o.bound_box:
            w=o.matrix_world@mathutils.Vector(c)
            mn=mathutils.Vector([min(a,b) for a,b in zip(mn,w)]); mx=mathutils.Vector([max(a,b) for a,b in zip(mx,w)])
ctr=(mn+mx)/2; r=max(mx-mn)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); bpy.context.scene.collection.objects.link(cam)
cam.location=ctr+mathutils.Vector((r*1.1,-r*1.3,r*0.7))
cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.context.scene.camera=cam
s=bpy.context.scene; s.render.engine='BLENDER_WORKBENCH'; s.render.resolution_x=s.render.resolution_y=768
s.display.shading.light='STUDIO'; s.display.shading.color_type='MATERIAL'
s.world=bpy.data.worlds.new('w'); s.world.color=(0.17,0.18,0.2)
s.render.filepath=out; bpy.ops.render.render(write_still=True)
