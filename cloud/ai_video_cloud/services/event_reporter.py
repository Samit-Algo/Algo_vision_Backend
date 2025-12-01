from typing import Dict, Any
import os
import httpx


class EventReporter:
    def __init__(self, api_base_url: str | None = None) -> None:
        self.api_base_url = (api_base_url or os.getenv("API_BASE_URL") or "http://localhost:8000").rstrip("/")
        self.device_id = os.getenv("DEVICE_ID", "DEV-790EECBE4CF2")
        self.device_token = os.getenv("DEVICE_TOKEN", "iF3MNtNx5jVDtacCmwlPZjMPROhSu8O1Om-3WEaFnqc")

    def report_event(self, agent_id: str, payload: Dict[str, Any]) -> None:
        """
        Sends event to cloud app:
        POST /devices/{device_id}/agents/{agent_id}/events?device_token=...
        """
        if not self.device_id or not self.device_token:
            print("[event_reporter] ⚠️ DEVICE_ID/DEVICE_TOKEN env not set; skipping event report")
            return
        url = f"{self.api_base_url}/devices/{self.device_id}/agents/{agent_id}/events"
        params = {"device_token": self.device_token}
        try:
            with httpx.Client(timeout=10) as client:
                resp = client.post(url, params=params, json=payload)
                if resp.status_code >= 300:
                    print(f"[event_reporter] ⚠️ Failed to report event: {resp.status_code} {resp.text}")
        except Exception as exc:  # noqa: BLE001
            print(f"[event_reporter] ⚠️ Error reporting event: {exc}")


