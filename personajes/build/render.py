"""Render built avatars (avatar.json + textures) as a lineup with Blender (bpy). Usage: python3 render.py out.png yaw_deg dir1 dir2 ..."""
import bpy, json, math, os, sys
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
OUT,YAW,dirs=args[0],float(args[1]),args[2:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def lin(c): return [x**2.2 for x in c]
def material(name, tex=None, color=None, tint=None, alpha=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value=0.6
    if tex:
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(tex); t.interpolation='Linear'
        if color is not None:   # head: base colour under a transparent face decal
            mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='RGBA'
            mix.inputs['A'].default_value=lin(color)+[1]
            nt.links.new(t.outputs['Alpha'],mix.inputs['Factor']); nt.links.new(t.outputs['Color'],mix.inputs['B'])
            nt.links.new(mix.outputs['Result'],b.inputs['Base Color'])
        elif tint and tint!=[1,1,1]:
            mul=nt.nodes.new('ShaderNodeMix'); mul.data_type='RGBA'; mul.blend_type='MULTIPLY'; mul.inputs['Factor'].default_value=1
            nt.links.new(t.outputs['Color'],mul.inputs['A']); mul.inputs['B'].default_value=lin(tint)+[1]
            nt.links.new(mul.outputs['Result'],b.inputs['Base Color'])
        else:
            nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
        if alpha: nt.links.new(t.outputs['Alpha'],b.inputs['Alpha'])
    else:
        b.inputs['Base Color'].default_value=lin(color or [.6,.6,.6])+[1]
    return m
def mesh_obj(name, d, mat, loc, parent):
    me=bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in d['verts']],[],[tuple(f) for f in d['faces']])
    uvl=me.uv_layers.new()
    for poly in me.polygons:
        for li,vi in zip(poly.loop_indices,poly.vertices):
            u,v=d['uvs'][vi]; uvl.data[li].uv=(u,1-v)
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); o.data.materials.append(mat)
    o.location=loc; o.parent=parent; return o
SP=4.2
for i,dpath in enumerate(dirs):
    a=json.load(open(os.path.join(dpath,'avatar.json')))
    root=bpy.data.objects.new(a['name'],None); sc.collection.objects.link(root)
    body=material('body_'+a['name'],os.path.join(dpath,'body.png'))
    for pn,p in a['parts'].items():
        if pn=='Head': m=material('head_'+a['name'],os.path.join(dpath,p['texture']),color=p.get('color',[1,1,1]))
        else: m=body
        mesh_obj(pn,p,m,p['center'],root)
    for ac in a['accessories']:
        base=a['parts'][ac['part']]['center']
        m=material('acc',os.path.join(dpath,ac['texture']),tint=ac.get('tint'),alpha=True) if ac.get('texture') else material('acc',color=[.3,.3,.3])
        mesh_obj('acc',ac,m,base,root)
    # Roblox: y up, front -z  ->  Blender: z up, front -y
    root.rotation_euler=(math.radians(90),0,math.radians(YAW)); h=a.get('height',1.0)
    root.scale=(h,h,h); root.location=((i-(len(dirs)-1)/2)*SP,0,3*h)
bpy.ops.mesh.primitive_plane_add(size=300); g=bpy.context.object; g.data.materials.append(material('g',color=[.92,.92,.93]))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs['Color'].default_value=lin([.91,.92,.94])+[1]; w.node_tree.nodes['Background'].inputs['Strength'].default_value=1.0
bpy.ops.object.light_add(type='SUN',rotation=(math.radians(45),0,math.radians(-30))); bpy.context.object.data.energy=2.5; bpy.context.object.data.angle=math.radians(10)
bpy.ops.object.camera_add(location=(0,-80,2.95),rotation=(math.radians(90),0,0)); cam=bpy.context.object; sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=max(len(dirs)*SP+0.6,8)
sc.render.engine='CYCLES'; sc.cycles.samples=40; sc.cycles.use_denoising=True
sc.render.resolution_x=max(300*len(dirs),800); sc.render.resolution_y=int(sc.render.resolution_x*7.0/cam.data.ortho_scale)
sc.view_settings.view_transform='Standard'; sc.render.filepath=OUT
bpy.ops.render.render(write_still=True); print('DONE',OUT)
