"""VISION FX 25: standalone FFmpeg export backend."""
import subprocess
from pathlib import Path
import tempfile

DEFAULTS = dict(codec="hevc", width=3840, height=2160, fps=120, bitrate=80, depth=10)
ENCODERS = {
    "h264": ("h264_amf", "h264_nvenc", "libx264"),
    "hevc": ("hevc_amf", "hevc_nvenc", "libx265"),
    "av1": ("av1_amf", "av1_nvenc", "libsvtav1"),
    "vp9": ("libvpx-vp9",), "vp8": ("libvpx",),
    "prores": ("prores_ks",), "dnxhr": ("dnxhd",), "mpeg2": ("mpeg2video",),
}
CONTAINERS = {
    "mp4": {"h264","hevc","av1","mpeg2"},
    "mkv": set(ENCODERS), "mov": {"h264","hevc","prores","dnxhr"},
    "webm": {"vp8","vp9","av1"}, "avi": {"h264","mpeg2"},
    "ts": {"h264","hevc","mpeg2"}, "mxf": {"mpeg2","dnxhr"},
}

def candidates(codec, device="auto", fallback=True):
    encoders = ENCODERS[codec]
    if device == "cpu":
        return [e for e in encoders if not e.endswith(("_amf","_nvenc"))]
    return [e for e in encoders if (device == "auto" and e.endswith(("_amf","_nvenc"))) or e.endswith("_"+device) or (fallback and not e.endswith(("_amf","_nvenc")))]

def video_args(encoder, width, height, fps, bitrate, depth):
    if width <= 0 or height <= 0 or width % 2 or height % 2 or fps <= 0 or bitrate <= 0:
        raise ValueError("Invalid export dimensions, fps or bitrate")
    if depth not in (8,10):
        raise ValueError("Only 8 and 10 bit export are implemented")
    if depth == 10 and encoder.startswith(("h264_","libx264","libvpx","mpeg2")) and encoder != "libvpx-vp9":
        raise ValueError("Selected encoder does not support this 10-bit profile")
    pix = "p010le" if depth == 10 and encoder.endswith(("_amf","_nvenc")) else "yuv420p10le" if depth == 10 else "yuv420p"
    args = ["-vf",f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,fps={fps}", "-c:v",encoder,"-pix_fmt",pix,"-b:v",f"{bitrate}M"]
    if encoder.endswith("_amf"):
        args += ["-quality","quality"]
    elif encoder.endswith("_nvenc"):
        args += ["-preset","p7"]
    elif encoder in ("libx264","libx265"):
        args += ["-preset","slow"]
    if encoder == "prores_ks":
        args += ["-profile:v","3","-pix_fmt","yuv422p10le"]
    if encoder == "dnxhd":
        args += ["-profile:v","dnxhr_hqx" if depth == 10 else "dnxhr_hq","-pix_fmt","yuv422p10le" if depth == 10 else "yuv422p"]
    return args

def probe(ffmpeg, encoder, settings):
    try:
        args = video_args(encoder, **settings)
        result = subprocess.run([ffmpeg,"-hide_banner","-loglevel","error","-f","lavfi","-i","color=s=320x240:r=30","-frames:v","4",*args,"-f","null","-"],capture_output=True,timeout=45)
        return result.returncode == 0, result.stderr.decode(errors="replace")
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        return False,str(exc)

def export_command(ffmpeg, source, target, codec="hevc", device="auto", fallback=True, **settings):
    config = {k:v for k,v in DEFAULTS.items() if k != "codec"}
    config.update(settings)
    ext = Path(target).suffix.lower().lstrip(".")
    if codec not in CONTAINERS.get(ext,set()):
        raise ValueError("Incompatible codec/container")
    if Path(source).resolve() == Path(target).resolve():
        raise ValueError("Source and target must differ")
    errors = []
    for encoder in candidates(codec,device,fallback):
        ok, error = probe(ffmpeg,encoder,config)
        if ok:
            audio = "libopus" if ext == "webm" else "pcm_s16le" if ext == "mxf" else "aac"
            return [ffmpeg,"-nostdin","-n","-i",str(source),*video_args(encoder,**config),"-c:a",audio,str(target)],encoder
        errors.append(encoder+": "+error)
    raise RuntimeError("No compatible encoder: "+"; ".join(errors))
