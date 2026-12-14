"""Encode PNG sequences (RGBA, same size) as VP9 WebM with alpha, using Blender's own FFmpeg: nothing to install.
blender -b --factory-startup --python encode_webm.py -- <jobs.json>
jobs.json: [{"frames": [png, ...], "out": "x.webm", "fps": 24, "crf": "MEDIUM"}, ...]"""
import bpy, sys, json, os

jobs = json.load(open(sys.argv[sys.argv.index('--') + 1]))
for job in jobs:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    frames = job['frames']
    img = bpy.data.images.load(frames[0]); w, h = img.size; bpy.data.images.remove(img)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.fps = job.get('fps', 24); sc.render.fps_base = 1
    sc.frame_start, sc.frame_end = 1, len(frames)
    sc.sequence_editor_create()
    seq = sc.sequence_editor
    strips = seq.strips if hasattr(seq, 'strips') else seq.sequences
    d = os.path.dirname(frames[0])
    st = strips.new_image('layer', frames[0], channel=1, frame_start=1)
    for f in frames[1:]: st.elements.append(os.path.basename(f))
    st.alpha_mode = 'STRAIGHT'; st.blend_type = 'ALPHA_OVER'
    st.frame_final_duration = len(frames)
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    r = sc.render
    im = r.image_settings
    if hasattr(im, 'media_type'): im.media_type = 'VIDEO'
    im.file_format = 'FFMPEG'
    r.ffmpeg.format = 'WEBM'; r.ffmpeg.codec = 'WEBM'
    im.color_mode = 'RGBA'
    r.ffmpeg.constant_rate_factor = job.get('crf', 'MEDIUM')
    r.ffmpeg.ffmpeg_preset = 'BEST'
    r.ffmpeg.gopsize = job.get('gop', 48)
    r.ffmpeg.audio_codec = 'NONE'
    r.use_sequencer = True; r.use_compositing = False
    r.filepath = job['out']; r.use_file_extension = False
    bpy.ops.render.render(animation=True)
    print("WEBM", job['out'], len(frames), w, h, os.path.getsize(job['out']) // 1024, "KB")
