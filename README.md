# rtsp-pi

Dockerized RTSP streaming server for the Raspberry Pi camera, built on GStreamer.

Captures video from a Pi camera module via `libcamerasrc`, encodes it to H.264 using the hardware encoder, and serves it as an RTSP stream over TCP.

## Quick start

Build and push to your registry:

```bash
docker build -t localhost:5000/rtsp-pi .
docker push localhost:5000/rtsp-pi
```

Deploy on the Pi:

```bash
scp deploy.sh pi@<pi-hostname>:~/
ssh pi@<pi-hostname> ./deploy.sh
```

The stream will be available at:

```
rtsp://<pi-hostname>:8554/camera
```

## Playback

The server uses TCP transport. Configure your client accordingly.

**VLC:** Set Preferences > Input/Codecs > RTP over RTSP (TCP), then open the stream URL.

**ffplay:**

```bash
ffplay -rtsp_transport tcp rtsp://<pi-hostname>:8554/camera
```

**ffmpeg (record to file):**

```bash
ffmpeg -rtsp_transport tcp -i rtsp://<pi-hostname>:8554/camera -t 10 -c copy clip.mp4
```

## Configuration

All settings are controlled via environment variables. Edit `deploy.sh` or `docker-compose.yml` to change them.

| Variable | Default | Description |
|---|---|---|
| `WIDTH` | `1280` | Frame width in pixels |
| `HEIGHT` | `1080` | Frame height in pixels |
| `FRAMERATE` | `15` | Frames per second |
| `RTSP_PORT` | `8554` | RTSP server port |
| `MOUNT_POINT` | `/camera` | RTSP stream path |
| `BITRATE` | `2000000` | Encoder bitrate in bps (used by `x264enc` only) |
| `ENCODER` | `v4l2h264enc` | Encoder element (`v4l2h264enc` for Pi 4 HW, `x264enc` for SW fallback) |
| `CAMERA_SOURCE` | `libcamerasrc` | Camera source (`libcamerasrc`, `/dev/video0`, or a custom GStreamer element) |

## Deploy script

`deploy.sh` is designed to run directly on the Pi. It pulls the image from a registry, stops any existing container, and starts a new one.

Override the registry:

```bash
REGISTRY=myregistry:5000 ./deploy.sh
```

## Requirements

- Raspberry Pi with a camera module (tested with IMX708 on Pi 4)
- Docker on the Pi
- The image is built on `debian:trixie-slim` with `libcamera-ipa` — the Pi host should also be running Debian Trixie / Pi OS Bookworm+ for ABI compatibility
