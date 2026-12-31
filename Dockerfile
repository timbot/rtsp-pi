FROM debian:trixie-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-gi \
    gir1.2-gst-rtsp-server-1.0 \
    gstreamer1.0-tools \
    gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-plugins-ugly \
    gstreamer1.0-libcamera \
    gstreamer1.0-x \
    libcamera-ipa \
    v4l-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY rtsp_server.py .

ENV PYTHONUNBUFFERED=1
ENV WIDTH=1280
ENV HEIGHT=1080
ENV FRAMERATE=15
ENV RTSP_PORT=8554
ENV MOUNT_POINT=/camera
ENV BITRATE=2000000
ENV ENCODER=v4l2h264enc
ENV CAMERA_SOURCE=libcamerasrc
ENV HDR=""
ENV AE_EXPOSURE_MODE=""
ENV AE_METERING_MODE=""
ENV AE_CONSTRAINT_MODE=""
ENV EXPOSURE_VALUE=""
ENV AF_MODE=""
ENV LENS_POSITION=""
ENV SHARPNESS=""
ENV CONTRAST=""
ENV BRIGHTNESS=""
ENV SATURATION=""
ENV SCALER_CROP=""

EXPOSE 8554

CMD ["python3", "rtsp_server.py"]
