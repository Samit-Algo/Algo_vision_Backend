from typing import Dict, Any, List, Optional, Tuple
import time
from datetime import datetime, timezone

try:
    import cv2  # type: ignore
except Exception:  # noqa: BLE001
    cv2 = None  # type: ignore[assignment]

from ..rule_engine.engine import evaluate_rules
from ..rule_engine import registry as _load_registry  # noqa: F401  # ensure rules register
from ..streaming.frame_hub import reconstruct_frame
from ..services.event_reporter import EventReporter
from ..services.status_reporter import StatusReporter
import base64
import os

# Hardcoded YOLOv8 model path (same as your agent)
MODEL_PATH = r"C:\Algo Orange\Algo_vision_Backend\cloud\ai_video_cloud\model\yolov8n.pt"
YOLO_MODEL = None  # loaded lazily per-process
YOLO_AVAILABLE = True
try:
    from ultralytics import YOLO  # type: ignore
except Exception:  # noqa: BLE001
    YOLO_AVAILABLE = False


def _parse_iso_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    if not dt_str or not isinstance(dt_str, str):
        return None
    value = dt_str.strip()
    if not value:
        return None
    try:
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except Exception:
        return None


def annotate_frame_with_detections(frame, detections: Dict[str, Any], filter_classes: Optional["set[str]"] = None):
    """
    Draw YOLO detections (boxes + labels) on a copy of the frame.
    Expects detections to contain 'boxes' = [[x1,y1,x2,y2], ...], 'classes' = [name,...], 'scores' = [0-1,...]
    """
    if cv2 is None or frame is None:
        return frame
    try:
        annotated_frame = frame.copy()
        bounding_boxes = detections.get("boxes") or []
        class_names = detections.get("classes") or []
        confidence_scores = detections.get("scores") or []
        frame_height, frame_width = annotated_frame.shape[:2]
        for i, box in enumerate(bounding_boxes):
            # If filtering is requested, skip non-matching classes
            if filter_classes is not None:
                detected_name = str(class_names[i]) if i < len(class_names) else ""
                if detected_name.strip().lower() not in filter_classes:
                    continue
            try:
                x1, y1, x2, y2 = box
                x1 = max(0, min(int(x1), frame_width - 1))
                y1 = max(0, min(int(y1), frame_height - 1))
                x2 = max(0, min(int(x2), frame_width - 1))
                y2 = max(0, min(int(y2), frame_height - 1))
            except Exception:
                continue
            detected_class_name = str(class_names[i]) if i < len(class_names) else ""
            confidence_score = float(confidence_scores[i]) if i < len(confidence_scores) else None
            box_label = detected_class_name
            if confidence_score is not None:
                box_label = f"{detected_class_name} {confidence_score:.2f}"
            rectangle_color = (0, 255, 0)  # green
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), rectangle_color, 2)
            if box_label:
                (text_width, text_height), _ = cv2.getTextSize(box_label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                cv2.rectangle(annotated_frame, (x1, y1 - text_height - 6), (x1 + text_width + 4, y1), rectangle_color, -1)
                cv2.putText(annotated_frame, box_label, (x1 + 2, y1 - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
        return annotated_frame
    except Exception:
        return frame


def open_video_capture(stream_url: str):
    if cv2 is None:
        print("[agent_worker] ❌ OpenCV (cv2) is not installed in this environment. Install with: pip install opencv-python")
        return None
    # Try FFMPEG backend first (better RTSP support), then fallback to default
    video_capture = cv2.VideoCapture(stream_url, cv2.CAP_FFMPEG)
    if not video_capture or not video_capture.isOpened():
        if video_capture:
            try:
                video_capture.release()
            except Exception:
                pass
        video_capture = cv2.VideoCapture(stream_url, cv2.CAP_ANY)
    if not video_capture or not video_capture.isOpened():
        return None
    try:
        # Smaller buffer to reduce latency; some backends ignore this
        video_capture.set(cv2.CAP_PROP_BUFFERSIZE, 2)
    except Exception:
        pass
    return video_capture


def extract_detections_from_frame(frame) -> Dict[str, Any]:
    """
    Run YOLOv8 detection on the frame and return classes/scores/boxes.
    Falls back to empty detections if model/package is unavailable.
    """
    detection_timestamp = datetime.now(timezone.utc)
    global YOLO_MODEL
    if not YOLO_AVAILABLE:
        return {"classes": [], "scores": [], "boxes": [], "timestamp": detection_timestamp, "ts": detection_timestamp}
    # Lazy-load model once per process
    if YOLO_MODEL is None:
        try:
            if not os.path.isfile(MODEL_PATH):
                print(f"[agent_worker] ❌ YOLO model file not found at: {MODEL_PATH}")
                return {"classes": [], "scores": [], "boxes": [], "timestamp": detection_timestamp, "ts": detection_timestamp}
            print(f"[agent_worker] 🧠 Loading YOLO model: {MODEL_PATH}")
            YOLO_MODEL = YOLO(MODEL_PATH)
        except Exception as exc:  # noqa: BLE001
            print(f"[agent_worker] ❌ Failed to load YOLO model: {exc}")
            return {"classes": [], "scores": [], "boxes": [], "timestamp": detection_timestamp, "ts": detection_timestamp}
    try:
        inference_results = YOLO_MODEL(frame, verbose=False)
        if not inference_results:
            return {"classes": [], "scores": [], "boxes": [], "timestamp": detection_timestamp, "ts": detection_timestamp}
        inference_result = inference_results[0]
        # Extract classes, scores, boxes
        class_indices: List[int] = []
        confidence_scores: List[float] = []
        bounding_boxes: List[List[float]] = []
        if hasattr(inference_result, "boxes") and inference_result.boxes is not None:
            try:
                class_indices = inference_result.boxes.cls.tolist()
            except Exception:
                class_indices = []
            try:
                confidence_scores = inference_result.boxes.conf.tolist()
            except Exception:
                confidence_scores = []
            try:
                bounding_boxes = inference_result.boxes.xyxy.tolist()
            except Exception:
                bounding_boxes = []
        # Map indices to class names
        class_names: List[str] = []
        for class_index in class_indices or []:
            try:
                class_name = inference_result.names[int(class_index)] if hasattr(inference_result, "names") else YOLO_MODEL.names[int(class_index)]  # type: ignore[attr-defined]
            except Exception:
                class_name = str(int(class_index))
            class_names.append(str(class_name))
        return {
            "classes": class_names,
            "scores": confidence_scores,
            "boxes": bounding_boxes,
            "timestamp": detection_timestamp,
            "ts": detection_timestamp,  # kept for backward compatibility
        }
    except Exception as exc:  # noqa: BLE001
        print(f"[agent_worker] ⚠️ YOLO inference error: {exc}")
        return {"classes": [], "scores": [], "boxes": [], "timestamp": detection_timestamp, "ts": detection_timestamp}


def run_agent(agent: Dict[str, Any], shared_store: Optional["Dict[str, Any]"] = None) -> None:
    agent_name = agent.get("agent_name") or f"agent-{agent.get('agent_id')}"
    agent_target_fps = int(agent.get("fps", 5))
    stream_url = str(agent.get("stream_url") or "").strip()
    camera_id = str(agent.get("camera_id") or "").strip()
    rules: List[Dict[str, Any]] = agent.get("rules") or []
    run_mode = str(agent.get("run_mode") or "continuous").strip().lower()
    # patrol parameters (used when run_mode == "patrol")
    try:
        interval_minutes = int(agent.get("interval_minutes", 5) or 5)
    except Exception:
        interval_minutes = 5
    try:
        check_duration_seconds = int(agent.get("check_duration_seconds", 10) or 10)
    except Exception:
        check_duration_seconds = 10
    # absolute schedule window
    start_at_dt = _parse_iso_datetime(agent.get("start_at"))
    end_at_dt = _parse_iso_datetime(agent.get("end_at"))
    use_shared_frame_hub = bool(camera_id and shared_store is not None)
    video_capture = None
    if not use_shared_frame_hub:
        if not stream_url:
            print(f"[agent_worker] ❌ No stream_url for agent {agent_name}")
            return
        print(f"[agent_worker] 🎥 Opening stream: {stream_url}")
        video_capture = open_video_capture(stream_url)
        if video_capture is None:
            print(f"[agent_worker] ❌ Unable to open stream for agent {agent_name}. Ensure RTSP is reachable and OpenCV has FFMPEG support.")
            return

    # wait until start window if scheduled in the future
    if start_at_dt is not None:
        while True:
            now_utc = datetime.now(timezone.utc)
            if now_utc >= start_at_dt:
                break
            if end_at_dt is not None and now_utc >= end_at_dt:
                return
            time.sleep(1.0)

    min_frame_interval_seconds = 1.0 / max(1, agent_target_fps)
    next_frame_deadline_seconds = time.time()
    rule_state: Dict[int, Dict[str, Any]] = {}
    try:
        event_reporter = EventReporter()
        status_reporter = StatusReporter()

        # Initial status based on schedule
        now_initial = datetime.now(timezone.utc)
        if start_at_dt is not None and now_initial < start_at_dt:
            status_reporter.report_status(
                agent_id=str(agent.get("agent_id") or ""),
                status="scheduled",
                details={
                    "start_at": agent.get("start_at"),
                    "end_at": agent.get("end_at"),
                    "run_mode": run_mode,
                },
            )
        else:
            status_reporter.report_status(
                agent_id=str(agent.get("agent_id") or ""),
                status="running",
                details={"run_mode": run_mode},
            )

        def _process_and_report_one(shared_entry: Optional[Dict[str, Any]]) -> None:
            if use_shared_frame_hub:
                entry = shared_entry if shared_entry is not None else (shared_store.get(camera_id, {}) if shared_store is not None else {})
                local_frame = reconstruct_frame(entry)
                if local_frame is None:
                    time.sleep(0.05)
                    return
                frame_local = local_frame
                detections_local = extract_detections_from_frame(frame_local)
            else:
                is_ok, local_frame = video_capture.read()  # type: ignore[union-attr]
                if not is_ok:
                    time.sleep(0.2)
                    return
                frame_local = local_frame
                detections_local = extract_detections_from_frame(frame_local)

            evt = evaluate_rules(rules, detections_local, agent, rule_state, detections_local["timestamp"])
            if not evt or not evt.get("label"):
                return
            evt_label = str(evt["label"]).strip()
            frame_b64 = None
            try:
                if frame_local is not None and cv2 is not None:
                    target_class_names: Optional[set[str]] = None
                    if isinstance(evt.get("target_classes"), list):
                        target_class_names = {str(c).strip().lower() for c in evt["target_classes"]}
                    elif isinstance(evt.get("target_class"), str) and evt["target_class"]:
                        target_class_names = {str(evt["target_class"]).strip().lower()}
                    annotated = annotate_frame_with_detections(frame_local, detections_local, filter_classes=target_class_names)
                    ok, enc = cv2.imencode(".jpg", annotated, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
                    if ok:
                        frame_b64 = base64.b64encode(enc.tobytes()).decode("ascii")
            except Exception:
                frame_b64 = None
            payload = {
                "camera_id": camera_id,
                "label": evt_label,
                "rule_index": evt.get("rule_index"),
                "video_time": None,
                "ts_iso": detections_local["timestamp"].replace(microsecond=0).isoformat().replace("+00:00", "Z"),
                "details": {k: v for k, v in evt.items() if k not in {"label", "rule_index"}},
                "frame_jpeg_b64": frame_b64,
            }
            event_reporter.report_event(agent_id=str(agent.get("agent_id") or ""), payload=payload)

        if run_mode == "patrol":
            interval_seconds = max(0, int(interval_minutes) * 60)
            window_seconds = max(1, int(check_duration_seconds))
            print(f"[agent_worker] 💤 Patrol mode | sleep={interval_seconds}s window={window_seconds}s fps={agent_target_fps}")
            while True:
                # Respect end window quickly during sleep
                wake_at = time.time() + float(interval_seconds)
                while time.time() < wake_at:
                    now_utc = datetime.now(timezone.utc)
                    if end_at_dt is not None and now_utc >= end_at_dt:
                        status_reporter.report_status(
                            agent_id=str(agent.get("agent_id") or ""),
                            status="completed",
                            details={"reason": "end_at_reached"},
                        )
                        return
                    time.sleep(1.0)
                # Detection window
                rule_state = {}
                window_end_at = time.time() + float(window_seconds)
                next_frame_deadline_seconds = time.time()
                while time.time() < window_end_at:
                    now_utc = datetime.now(timezone.utc)
                    if end_at_dt is not None and now_utc >= end_at_dt:
                        status_reporter.report_status(
                            agent_id=str(agent.get("agent_id") or ""),
                            status="completed",
                            details={"reason": "end_at_reached"},
                        )
                        return
                    current_time_seconds = time.time()
                    if current_time_seconds < next_frame_deadline_seconds:
                        time.sleep(max(0.0, next_frame_deadline_seconds - current_time_seconds))
                    next_frame_deadline_seconds = max(next_frame_deadline_seconds + min_frame_interval_seconds, time.time())
                    shared_entry = shared_store.get(camera_id, {}) if (use_shared_frame_hub and shared_store is not None) else None
                    _process_and_report_one(shared_entry)
        else:
            while True:
                now_utc = datetime.now(timezone.utc)
                if end_at_dt is not None and now_utc >= end_at_dt:
                    status_reporter.report_status(
                        agent_id=str(agent.get("agent_id") or ""),
                        status="completed",
                        details={"reason": "end_at_reached"},
                    )
                    return
                current_time_seconds = time.time()
                if current_time_seconds < next_frame_deadline_seconds:
                    time.sleep(max(0.0, next_frame_deadline_seconds - current_time_seconds))
                next_frame_deadline_seconds = max(next_frame_deadline_seconds + min_frame_interval_seconds, time.time())
                shared_entry = shared_store.get(camera_id, {}) if (use_shared_frame_hub and shared_store is not None) else None
                _process_and_report_one(shared_entry)
    except KeyboardInterrupt:
        try:
            StatusReporter().report_status(
                agent_id=str(agent.get("agent_id") or ""),
                status="stopped",
                details={"reason": "keyboard_interrupt"},
            )
        except Exception:
            pass
    finally:
        if video_capture is not None:
            try:
                video_capture.release()
            except Exception:
                pass



