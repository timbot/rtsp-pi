#!/usr/bin/env python3
"""GStreamer RTSP server for Raspberry Pi camera."""

import glob
import os
import signal
import subprocess
import sys

import gi

gi.require_version("Gst", "1.0")
gi.require_version("GstRtsp", "1.0")
gi.require_version("GstRtspServer", "1.0")
from gi.repository import GLib, Gst, GstRtsp, GstRtspServer


LIBCAMERA_PROPS = [
    ("AE_EXPOSURE_MODE", "ae-exposure-mode"),
    ("AE_METERING_MODE", "ae-metering-mode"),
    ("AE_CONSTRAINT_MODE", "ae-constraint-mode"),
    ("EXPOSURE_VALUE", "exposure-value"),
    ("AF_MODE", "af-mode"),
    ("LENS_POSITION", "lens-position"),
    ("SHARPNESS", "sharpness"),
    ("CONTRAST", "contrast"),
    ("BRIGHTNESS", "brightness"),
    ("SATURATION", "saturation"),
    ("SCALER_CROP", "scaler-crop"),
]


def parse_bool_env(name):
    raw = os.environ.get(name, "").strip().lower()
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    return None


def apply_sensor_hdr(hdr_enabled):
    """Toggle sensor-level hardware HDR (e.g. IMX708 wide_dynamic_range) before opening libcamera."""
    if hdr_enabled is None:
        return
    val = 1 if hdr_enabled else 0
    subdevs = sorted(glob.glob("/dev/v4l-subdev*"))
    for dev in subdevs:
        try:
            probe = subprocess.run(
                ["v4l2-ctl", "-d", dev, "--list-ctrls"],
                capture_output=True,
                text=True,
                timeout=3,
            )
        except FileNotFoundError:
            print("Warning: v4l2-ctl not installed; cannot configure sensor HDR", file=sys.stderr)
            return
        except Exception:
            continue
        if "wide_dynamic_range" in probe.stdout:
            res = subprocess.run(
                ["v4l2-ctl", "-d", dev, "--set-ctrl", f"wide_dynamic_range={val}"],
                capture_output=True,
                text=True,
                timeout=3,
            )
            if res.returncode == 0:
                print(f"Configured hardware HDR on {dev}: wide_dynamic_range={val}")
            else:
                err = (res.stderr or res.stdout).strip()
                print(f"Warning: failed to set wide_dynamic_range={val} on {dev}: {err}", file=sys.stderr)
            return
    print("Warning: no /dev/v4l-subdev* exposing wide_dynamic_range found; skipping HDR", file=sys.stderr)


def get_config():
    libcam_opts = {}
    for env_key, prop_name in LIBCAMERA_PROPS:
        val = os.environ.get(env_key, "").strip()
        if val != "":
            libcam_opts[prop_name] = val
    return {
        "width": int(os.environ.get("WIDTH", "1280")),
        "height": int(os.environ.get("HEIGHT", "1080")),
        "framerate": int(os.environ.get("FRAMERATE", "15")),
        "port": os.environ.get("RTSP_PORT", "8554"),
        "mount_point": os.environ.get("MOUNT_POINT", "/camera"),
        "bitrate": int(os.environ.get("BITRATE", "2000000")),
        "encoder": os.environ.get("ENCODER", "v4l2h264enc"),
        "camera_source": os.environ.get("CAMERA_SOURCE", "libcamerasrc"),
        "hdr": parse_bool_env("HDR"),
        "libcam_opts": libcam_opts,
    }


def build_encoder_element(config):
    encoder = config["encoder"]
    if encoder == "v4l2h264enc":
        return (
            "v4l2h264enc output-io-mode=mmap "
            'extra-controls="controls,repeat_sequence_header=1" ! '
            "video/x-h264,profile=constrained-baseline,level=(string)4.1"
        )
    elif encoder == "x264enc":
        bitrate_kbps = config["bitrate"] // 1000
        return (
            f"x264enc tune=zerolatency bitrate={bitrate_kbps} "
            f"speed-preset=ultrafast"
        )
    else:
        return encoder


def build_pipeline(config):
    source = config["camera_source"].strip()

    if source == "libcamerasrc" or source.startswith("libcamerasrc "):
        parts = [source]
        for prop, val in config["libcam_opts"].items():
            if f"{prop}=" not in source:
                if prop == "scaler-crop":
                    cleaned = val.strip().strip('"').strip("'").strip("<>").strip()
                    nums = [n.strip() for n in cleaned.split(",") if n.strip()]
                    if len(nums) == 4:
                        parts.append(f'scaler-crop="<{", ".join(nums)}>"')
                else:
                    parts.append(f"{prop}={val}")
        src = " ".join(parts)
    elif source.startswith("/dev/"):
        src = f"v4l2src device={source}"
    else:
        src = source

    caps = (
        f"video/x-raw,format=YUY2,width={config['width']},"
        f"height={config['height']},"
        f"framerate={config['framerate']}/1"
    )
    encoder = build_encoder_element(config)

    pipeline = (
        f"( {src} ! {caps} ! videoconvert ! "
        f"{encoder} ! h264parse ! "
        f"rtph264pay config-interval=1 name=pay0 pt=96 )"
    )
    return pipeline


def main():
    config = get_config()
    apply_sensor_hdr(config["hdr"])

    Gst.init(None)

    server = GstRtspServer.RTSPServer()
    server.set_service(config["port"])

    factory = GstRtspServer.RTSPMediaFactory()
    pipeline = build_pipeline(config)
    factory.set_launch(pipeline)
    factory.set_shared(True)
    factory.set_eos_shutdown(False)
    factory.set_protocols(GstRtsp.RTSPLowerTrans.TCP)

    mounts = server.get_mount_points()
    mounts.add_factory(config["mount_point"], factory)

    server.attach(None)

    url = f"rtsp://<pi-ip>:{config['port']}{config['mount_point']}"
    print(f"RTSP server started")
    print(f"  Stream URL: {url}")
    print(f"  Resolution: {config['width']}x{config['height']}")
    print(f"  Framerate:  {config['framerate']} fps")
    print(f"  Encoder:    {config['encoder']}")
    print(f"  Source:     {config['camera_source']}")
    print(f"  Pipeline:   {pipeline}")

    loop = GLib.MainLoop()
    signal.signal(signal.SIGINT, lambda *_: loop.quit())
    signal.signal(signal.SIGTERM, lambda *_: loop.quit())

    try:
        loop.run()
    except KeyboardInterrupt:
        pass

    print("Shutting down")


if __name__ == "__main__":
    main()
