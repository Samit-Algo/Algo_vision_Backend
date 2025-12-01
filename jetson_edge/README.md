Jetson Edge Backend
===================

Purpose
-------
On-premise, low-latency video processing with optimized TensorRT/YOLO pipelines. Provides local APIs for live streaming, analytics, alerts, device status, and optional frame forwarding to cloud VLM.

Structure
---------
- `api/` local APIs and websockets
- `pipelines/` real-time video analytics pipelines (detection, pose, activity)
- `services/` business services (rules, alerts, device mgmt)
- `adapters/` hardware/runtime adapters (GStreamer, RTSP, TensorRT)
- `streaming/` live stream serving and muxing
- `trt_engines/` optimized TensorRT engine binaries and metadata
- `agents/` edge agent implementations using the shared framework
- `config/` device and runtime configuration
- `tests/` unit/integration tests
- `logs/` runtime logs (git-ignored)


