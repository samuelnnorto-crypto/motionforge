"""Load Detent-D01.blend in a background Blender process and pass this file to -P."""
import bpy
s=bpy.context.scene
names=['Chassis','Circuit','Encoder','Cover','Dial','Fasteners']
assert not bpy.data.libraries and not bpy.data.texts
assert (s.frame_start,s.frame_end,s.render.fps)==(1,288,24)
for f in range(1,289):
    s.frame_set(f)
    base,board,encoder,plate,dial,bolts=[s.objects[n].location.z for n in names]
    assert base==0 and -1e-5<=board<=encoder+.00001 and encoder<plate+.001
    assert plate<=dial+.001 and plate<=bolts+.001
    if f in [1,288]:assert sum(map(abs,[board,encoder,plate,dial,bolts]))<.001
    if f==146: assert dial>5 and plate>3 and board>1
print('Assembly transforms and dependencies verified.')
