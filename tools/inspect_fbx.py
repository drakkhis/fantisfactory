# blender -b --python tools/inspect_fbx.py -- <fbx> [<fbx> ...]
import bpy, sys, json
import io_scene_fbx.import_fbx as _ifbx  # skip blendshapes: Blender can't read in-between shapes and we don't need them
_ifbx.blen_read_shapes = lambda *a, **k: {}
import mathutils as _mu
class _AS(dict):
    def __missing__(self, k): return (_mu.Matrix(), None)  # Blender KeyError workaround for skinned meshes bound to a missing armature root
_oi = _ifbx.FbxImportHelperNode.__init__
def _ni(self,*a,**k):
    _oi(self,*a,**k); self.armature_setup=_AS()
_ifbx.FbxImportHelperNode.__init__=_ni
for path in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try: bpy.ops.import_scene.fbx(filepath=path)
    except Exception as e: print('REPORT', json.dumps({'file':path,'error':str(e)})); continue
    meshes=[o for o in bpy.data.objects if o.type=='MESH']
    arms=[o for o in bpy.data.objects if o.type=='ARMATURE']
    dg=bpy.context.evaluated_depsgraph_get()
    tris=0; per=[]
    import mathutils
    mn=mathutils.Vector((1e9,)*3); mx=mathutils.Vector((-1e9,)*3)
    for o in meshes:
        t=sum(len(p.vertices)-2 for p in o.data.polygons); tris+=t
        per.append((o.name,t,len(o.data.shape_keys.key_blocks) if o.data.shape_keys else 0,len(o.data.materials)))
        for c in o.bound_box:
            w=o.matrix_world@mathutils.Vector(c); mn=mn.__class__([min(a,b) for a,b in zip(mn,w)]); mx=mx.__class__([max(a,b) for a,b in zip(mx,w)])
    acts=[(a.name,round(a.frame_range[1]-a.frame_range[0]),) for a in bpy.data.actions]
    print('REPORT',json.dumps({'file':path.split('/')[-1],'tris':tris,'meshes':per,'bones':sum(len(a.data.bones) for a in arms),
      'dims_m':[round(x,2) for x in (mx-mn)],'actions':acts[:12],'n_actions':len(acts),'images':[i.name for i in bpy.data.images][:6]}))
