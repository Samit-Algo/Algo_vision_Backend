from typing import Dict, Any
import os
import httpx


class ConfigService:
    def __init__(self, api_base_url: str | None = None) -> None:
        self.api_base_url = (api_base_url or os.getenv("API_BASE_URL") or "http://localhost:8000").rstrip("/")

    def fetch_device_configuration(self, device_id: str, device_token: str) -> Dict[str, Any]:
        """
        Fetch device configuration from the app_cloud service.
        Note: For cloud-internal use you may later replace this with a trusted internal endpoint.
        """
        url = f"{self.api_base_url}/devices/{device_id}/configuration"
        params = {"device_token": device_token}
        with httpx.Client(timeout=10) as client:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            return resp.json()


