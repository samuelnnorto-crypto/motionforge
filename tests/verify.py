"""Run from any directory. Requires ffprobe on PATH."""
from pathlib import Path
import json,subprocess
root=Path(__file__).resolve().parents[1]
movie=root/'media/detent.mp4'
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',movie]))
[v]=info['streams']
assert (v['codec_type'],v['codec_name'],v['pix_fmt'])==('video','h264','yuv420p')
assert (v['width'],v['height'])==(1600,1200)
assert v['avg_frame_rate']=='24/1' and int(v['nb_read_frames'])==288
assert abs(float(v['duration'])-12)<.001
assert (root/'blender/Detent-D01.blend').read_bytes().startswith(b'BLENDER')
print('288 video frames, 24 fps, 12 seconds, H.264, no audio. Blender file present.')
