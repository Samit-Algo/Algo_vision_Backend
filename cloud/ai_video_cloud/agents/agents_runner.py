from typing import List, Dict, Any, Tuple
import os
from multiprocessing import Process, Manager, Queue

from ..services.config_service import ConfigService
from ..services.agent_builder import build_agents_from_config
from ..streaming.frame_hub import CameraPublisher, CameraCommand
from .agent_worker import run_agent


def start_for_device(device_id: str, device_token: str) -> Tuple[List[Process], Dict[str, Tuple[Process, Queue, str]]]:
    """
    Fetch config for a device, start one publisher per camera (max fps among its agents),
    and start one worker per agent.
    Returns: (worker_processes, camera_publishers)
    """
    config_service = ConfigService()
    config = config_service.fetch_device_configuration(device_id=device_id, device_token=device_token)
    agents: List[Dict[str, Any]] = build_agents_from_config(config)

    manager = Manager()
    shared_store: "Dict[str, Any]" = manager.dict()

    # Group agents by camera_id to determine publishers
    agents_by_camera: Dict[str, List[Dict[str, Any]]] = {}
    for a in agents:
        cam_id = str(a.get("camera_id") or "").strip()
        if cam_id:
            agents_by_camera.setdefault(cam_id, []).append(a)

    camera_publishers: Dict[str, Tuple[Process, Queue, str]] = {}
    for camera_id, camera_agents in agents_by_camera.items():
        stream_url = ""
        max_fps = 1.0
        for a in camera_agents:
            if not stream_url:
                stream_url = str(a.get("stream_url") or "")
            try:
                fps_val = float(a.get("fps", 1))
            except Exception:
                fps_val = 1.0
            if fps_val > max_fps:
                max_fps = fps_val
        if not stream_url:
            continue
        command_queue: Queue = Queue()
        publisher = CameraPublisher(
            camera_id=camera_id,
            source_uri=stream_url,
            shared_store=shared_store,
            command_queue=command_queue,
            initial_target_fps=max_fps,
        )
        publisher.start()
        camera_publishers[camera_id] = (publisher, command_queue, stream_url)
        print(f"[runner] 🎥 started publisher for camera {camera_id} at {max_fps} fps")

    # Start agent workers
    processes: List[Process] = []
    for agent in agents:
        p = Process(target=run_agent, args=(agent, shared_store))
        p.daemon = True
        p.start()
        processes.append(p)
        print(f"[runner] ▶️ started agent '{agent.get('agent_name')}' (pid={p.pid})")
    return processes, camera_publishers


def main() -> None:
    """
    Quick-start CLI for manual testing.
    Env:
      - DEVICE_ID
      - DEVICE_TOKEN
      - API_BASE_URL (optional)
    """
    device_id = os.getenv("DEVICE_ID", "DEV-790EECBE4CF2").strip()
    device_token = os.getenv("DEVICE_TOKEN", "iF3MNtNx5jVDtacCmwlPZjMPROhSu8O1Om-3WEaFnqc").strip()
    if not device_id or not device_token:
        raise RuntimeError("Set DEVICE_ID and DEVICE_TOKEN for runner.")
    procs, publishers = start_for_device(device_id, device_token)
    try:
        for p in procs:
            p.join()
    except KeyboardInterrupt:
        pass
    finally:
        for camera_id, (pub, cmd_q, _url) in list(publishers.items()):
            try:
                cmd_q.put(CameraCommand(kind="stop"))
            except Exception:
                pass
            if pub.is_alive():
                pub.terminate()


if __name__ == "__main__":
    main()



