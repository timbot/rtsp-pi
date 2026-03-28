#!/usr/bin/env bash
set -euo pipefail

REGISTRY="${REGISTRY:-localhost:5000}"
IMAGE="${REGISTRY}/rtsp-pi"
NAME="rtsp-pi"

echo "Pulling $IMAGE..."
docker pull "$IMAGE"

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
  -e WIDTH=1280 \
  -e HEIGHT=1080 \
  -e FRAMERATE=15 \
  -e RTSP_PORT=8554 \
  -e MOUNT_POINT=/camera \
  -e BITRATE=2000000 \
  -e ENCODER=v4l2h264enc \
  -e CAMERA_SOURCE=libcamerasrc \
  "$IMAGE"

echo "Waiting for startup..."
sleep 2
docker logs "$NAME" 2>&1 | tail -20
