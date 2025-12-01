from typing import Dict, Any
import os
import httpx


class StatusReporter:
    def __init__(self, api_base_url: str | None = None) -> None:
        self.api_base_url = (api_base_url or os.getenv("API_BASE_URL") or "http://localhost:8000").rstrip("/")
        self.device_id = os.getenv("DEVICE_ID", "DEV-790EECBE4CF2")
        self.device_token = os.getenv("DEVICE_TOKEN", "iF3MNtNx5jVDtacCmwlPZjMPROhSu8O1Om-3WEaFnqc")

    def report_status(self, agent_id: str, status: str, details: Dict[str, Any] | None = None) -> None:
        """
        Sends status update:
        POST /devices/{device_id}/agents/{agent_id}/status?device_token=...
        """
        if not self.device_id or not self.device_token:
            print("[status_reporter] ⚠️ DEVICE_ID/DEVICE_TOKEN env not set; skipping status report")
            return
        url = f"{self.api_base_url}/devices/{self.device_id}/agents/{agent_id}/status"
        params = {"device_token": self.device_token}
        payload = {"status": status, "details": details or {}}
        try:
            with httpx.Client(timeout=10) as client:
                resp = client.post(url, params=params, json=payload)
                if resp.status_code >= 300:
                    print(f"[status_reporter] ⚠️ Failed to report status: {resp.status_code} {resp.text}")
        except Exception as exc:  # noqa: BLE001
            print(f"[status_reporter] ⚠️ Error reporting status: {exc}")



