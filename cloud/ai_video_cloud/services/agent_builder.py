from typing import Dict, Any, List


def build_agents_from_config(config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Convert cloud device configuration into runnable agents for the cloud service.
    Each assigned_agent generates one agent bound to its camera stream.
    """
    device_id = str(config.get("device_id", "")).strip()
    assigned_cameras = config.get("assigned_cameras") or []
    assigned_agents = config.get("assigned_agents") or []
    processing_settings = config.get("processing_settings") or {}
    default_fps = int(processing_settings.get("default_fps", 15))

    cameras_by_id = {c.get("camera_id"): c for c in assigned_cameras if c.get("camera_id")}

    agents: List[Dict[str, Any]] = []
    for agent in assigned_agents:
        agent_id = str(agent.get("agent_id", "")).strip()
        if not agent_id:
            continue
        camera_id = str(agent.get("camera_id", "")).strip()
        cam = cameras_by_id.get(camera_id, {})
        stream_url = str(cam.get("stream_url") or "").strip()
        if not stream_url:
            continue
        agent_name = str(agent.get("name") or f"agent-{agent_id}").strip()
        fps = int(agent.get("fps", default_fps) or default_fps)
        model_name = str(agent.get("model") or "").strip()
        model_ids: List[str] = [model_name] if model_name else []

        # Optional scheduling and mode fields (pass-through when present)
        run_mode = str(agent.get("run_mode", "continuous")).strip().lower()
        # Patrol params (only relevant when run_mode == "patrol"; harmless otherwise)
        interval_minutes = None
        check_duration_seconds = None
        try:
            if agent.get("interval_minutes") is not None:
                interval_minutes = int(agent.get("interval_minutes"))
        except Exception:
            interval_minutes = None
        try:
            if agent.get("check_duration_seconds") is not None:
                check_duration_seconds = int(agent.get("check_duration_seconds"))
        except Exception:
            check_duration_seconds = None

        # Absolute start/end window (ISO-8601 strings, ideally UTC, e.g., "...Z")
        start_at = agent.get("start_at") or None
        end_at = agent.get("end_at") or None

        agents.append(
            {
                "device_id": device_id,
                "agent_id": agent_id,
                "agent_name": agent_name,
                "camera_id": camera_id,
                "stream_url": stream_url,
                "fps": fps,
                "model_ids": model_ids,
                "rules": agent.get("rules") or [],
                "run_mode": run_mode,
                "interval_minutes": interval_minutes,
                "check_duration_seconds": check_duration_seconds,
                "start_at": start_at,
                "end_at": end_at,
            }
        )
    return agents



