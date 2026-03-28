#!/usr/bin/env python3
"""GStreamer RTSP server for Raspberry Pi camera."""

import os
import signal
import sys

import gi

gi.require_version("Gst", "1.0")
gi.require_version("GstRtsp", "1.0")
gi.require_version("GstRtspServer", "1.0")
from gi.repository import GLib, Gst, GstRtsp, GstRtspServer


def get_config():
    return {
        "width": int(os.environ.get("WIDTH", "1280")),
        "height": int(os.environ.get("HEIGHT", "1080")),
        "framerate": int(os.environ.get("FRAMERATE", "15")),
        "port": os.environ.get("RTSP_PORT", "8554"),
        "mount_point": os.environ.get("MOUNT_POINT", "/camera"),
        "bitrate": int(os.environ.get("BITRATE", "2000000")),
        "encoder": os.environ.get("ENCODER", "v4l2h264enc"),
        "camera_source": os.environ.get("CAMERA_SOURCE", "libcamerasrc"),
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
    source = config["camera_source"]

    if source == "libcamerasrc":
        src = "libcamerasrc"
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
