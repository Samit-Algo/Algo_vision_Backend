"""
Centralized camera frame hub (cloud)
-----------------------------------

- One CameraPublisher process per camera_id for stream sources.
- Publisher decodes frames (via PyAV) and writes the latest BGR frame bytes and metadata
  into shared_store[camera_id].
- Runner sets the base FPS per camera to the max requested by its agents.
- Workers read the latest frame from shared_store at their desired FPS.
"""
import time
from dataclasses import dataclass
from multiprocessing import Process, Queue
from typing import Any, Dict, Optional, Tuple

import numpy as np

try:
    import av  # type: ignore
except Exception:  # noqa: BLE001
    av = None  # type: ignore[assignment]


@dataclass
class CameraCommand:
    kind: str  # "set_fps" | "stop"
    value: Optional[float] = None


def _now_monotonic() -> float:
    return time.monotonic()


class CameraPublisher(Process):
    def __init__(
        self,
        camera_id: str,
        source_uri: str,
        shared_store: "Dict[str, Any]",
        command_queue: "Queue",
        initial_target_fps: float = 10.0,
        reconnect_delay: float = 2.0,
    ) -> None:
        super().__init__(daemon=True)
        self.camera_id = camera_id
        self.source_uri = source_uri
        self.shared_store = shared_store
        self.command_queue: "Queue[CameraCommand]" = command_queue
        self.target_fps = max(1.0, float(initial_target_fps))
        self.reconnect_delay = reconnect_delay
        self._running = True

    def run(self) -> None:  # type: ignore[override]
        if av is None:
            self._publish_error("PyAV not available; cannot publish RTSP frames")
            return
        while self._running:
            try:
                print(f"[publisher {self.camera_id}] 🎥 Opening RTSP | initial_base_fps={self.target_fps}")
                rtsp_container = av.open(
                    self.source_uri,
                    format="rtsp",
                    options={"rtsp_transport": "tcp", "max_delay": "0"},
                )
                video_stream = rtsp_container.streams.video[0]
                frame_index = 0
                min_interval = 1.0 / max(1.0, self.target_fps)
                next_tick = _now_monotonic()
                stat_last = _now_monotonic()
                stat_frames = 0
                for frame in rtsp_container.decode(video_stream):
                    if not self._running:
                        break
                    self._drain_commands()
                    min_interval = 1.0 / max(1.0, self.target_fps)
                    now_ts = _now_monotonic()
                    if now_ts < next_tick:
                        time.sleep(max(0.0, next_tick - now_ts))
                    next_tick = max(next_tick + min_interval, _now_monotonic())
                    frame_bgr = frame.to_ndarray(format="bgr24")
                    h, w = int(frame_bgr.shape[0]), int(frame_bgr.shape[1])
                    frame_index += 1
                    payload = {
                        "shape": (h, w, 3),
                        "dtype": "uint8",
                        "frame_index": frame_index,
                        "ts_monotonic": _now_monotonic(),
                        "base_fps": float(self.target_fps),
                        "bytes": frame_bgr.tobytes(),
                    }
                    self.shared_store[self.camera_id] = payload
                    stat_frames += 1
                    if (now_ts - stat_last) >= 1.0:
                        # print(f"[publisher {self.camera_id}] ⏱️ produced_fps={stat_frames} target_base_fps={self.target_fps} last_frame_index={frame_index}")
                        stat_last = now_ts
                        stat_frames = 0
                time.sleep(self.reconnect_delay)
            except Exception as exc:  # noqa: BLE001
                self._publish_error(f"RTSP reconnecting due to: {exc}")
                time.sleep(self.reconnect_delay)

    def _drain_commands(self) -> None:
        try:
            while True:
                command: CameraCommand = self.command_queue.get_nowait()
                if command.kind == "set_fps" and command.value is not None:
                    prev = float(self.target_fps)
                    self.target_fps = max(1.0, float(command.value))
                    if abs(self.target_fps - prev) > 1e-6:
                        print(f"[publisher {self.camera_id}] 🔄 base_fps_update {prev} -> {self.target_fps}")
                elif command.kind == "stop":
                    self._running = False
                    break
        except Exception:
            pass

    def _publish_error(self, message: str) -> None:
        self.shared_store[self.camera_id] = {"error": str(message), "ts_monotonic": _now_monotonic()}


def reconstruct_frame(entry: Dict[str, Any]) -> Optional[np.ndarray]:
    try:
        if not entry or "bytes" not in entry or "shape" not in entry or "dtype" not in entry:
            return None
        buffer_bytes = entry["bytes"]
        shape: Tuple[int, int, int] = tuple(entry["shape"])  # type: ignore[assignment]
        dtype = np.dtype(entry["dtype"])
        flat = np.frombuffer(buffer_bytes, dtype=dtype)
        expected = int(shape[0]) * int(shape[1]) * int(shape[2])
        if flat.size != expected:
            return None
        return flat.reshape(shape)
    except Exception:
        return None


