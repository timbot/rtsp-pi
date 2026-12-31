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
| `HDR` | *(unset)* | Set to `1`/`true` or `0`/`false` to toggle sensor hardware HDR (`wide_dynamic_range` via `v4l2-ctl`, e.g. Sony IMX708) before opening the camera |
| `AE_EXPOSURE_MODE` | *(unset)* | `libcamerasrc` exposure profile (`normal`, `short`, `long`) |
| `AE_METERING_MODE` | *(unset)* | `libcamerasrc` metering mode (`centre-weighted`, `spot`, `matrix`) |
| `AE_CONSTRAINT_MODE` | *(unset)* | `libcamerasrc` AE constraint mode (`normal`, `highlight`) |
| `EXPOSURE_VALUE` | *(unset)* | EV compensation float (e.g. `0.5` for backlit rooms, `0.0` default) |
| `AF_MODE` | *(unset)* | Autofocus mode (`manual`, `auto`, `continuous`) |
| `LENS_POSITION` | *(unset)* | Fixed focus distance in diopters (`1 / meters`, e.g. `0.35` ≈ 2.8m) when `AF_MODE=manual` |
| `SHARPNESS` | *(unset)* | ISP sharpening float (e.g. `1.2`) |
| `CONTRAST` | *(unset)* | ISP contrast float (default `1.0`) |
| `BRIGHTNESS` | *(unset)* | ISP brightness float (`-1.0` to `1.0`) |
| `SATURATION` | *(unset)* | ISP saturation float (default `1.0`) |
| `SCALER_CROP` | *(unset)* | Digital zoom / sensor crop rectangle `x,y,width,height` in native sensor pixels (e.g. `1104,0,2400,2025` on IMX708 `4608×2592`) |

### Tuning tips (IMX708 / Camera Module 3)

- **Backlit doorways/windows:** `HDR=1` enables on-sensor staggered HDR with zero extra CPU overhead. Pair with `EXPOSURE_VALUE=0.5`–`0.7` for backlit interiors or `0.0`–`0.2` when looking outdoors.
- **Dark / low-light rooms:** Keep `HDR=0` and `AE_EXPOSURE_MODE=normal` for maximum low-light sensitivity when there is no bright outdoor glare.
- **Fixed cameras & glass reflections:** Prefer `AF_MODE=manual` with a calibrated `LENS_POSITION` (in diopters, `1/distance_m`) over `continuous` so autofocus never hunts in the dark or locks onto nearby glass decals.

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
