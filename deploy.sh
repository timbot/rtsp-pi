#!/usr/bin/env bash
set -euo pipefail

REGISTRY="${REGISTRY:-localhost:5000}"
IMAGE="${IMAGE:-${REGISTRY}/rtsp-pi}"
NAME="rtsp-pi"

if [ "${SKIP_PULL:-0}" != "1" ]; then
  echo "Pulling $IMAGE..."
  docker pull "$IMAGE"
fi

echo "Stopping existing container..."
docker rm -f "$NAME" 2>/dev/null || true

echo "Starting container..."
docker run -d \
  --name "$NAME" \
  --restart unless-stopped \
  --network host \
  --privileged \
  --device /dev/video0:/dev/video0 \
  -v /run/udev:/run/udev:ro \
  -e WIDTH="${WIDTH:-1280}" \
  -e HEIGHT="${HEIGHT:-1080}" \
  -e FRAMERATE="${FRAMERATE:-15}" \
  -e RTSP_PORT="${RTSP_PORT:-8554}" \
  -e MOUNT_POINT="${MOUNT_POINT:-/camera}" \
  -e BITRATE="${BITRATE:-2000000}" \
  -e ENCODER="${ENCODER:-v4l2h264enc}" \
  -e CAMERA_SOURCE="${CAMERA_SOURCE:-libcamerasrc}" \
  -e HDR="${HDR:-}" \
  -e AE_EXPOSURE_MODE="${AE_EXPOSURE_MODE:-}" \
  -e AE_METERING_MODE="${AE_METERING_MODE:-}" \
  -e AE_CONSTRAINT_MODE="${AE_CONSTRAINT_MODE:-}" \
  -e EXPOSURE_VALUE="${EXPOSURE_VALUE:-}" \
  -e AF_MODE="${AF_MODE:-}" \
  -e LENS_POSITION="${LENS_POSITION:-}" \
  -e SHARPNESS="${SHARPNESS:-}" \
  -e CONTRAST="${CONTRAST:-}" \
  -e BRIGHTNESS="${BRIGHTNESS:-}" \
  -e SATURATION="${SATURATION:-}" \
  -e SCALER_CROP="${SCALER_CROP:-}" \
  "$IMAGE"

echo "Waiting for startup..."
sleep 2
docker logs "$NAME" 2>&1 | tail -20
