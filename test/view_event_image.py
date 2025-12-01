import os
import base64
import httpx

"""
Fetch latest events for a device agent and save the latest event's frame JPEG to a file.

Env vars:
- API_BASE_URL (default http://localhost:8000)
- ACCESS_TOKEN (Bearer token from /auth/login)
- DEVICE_ID
- AGENT_ID
- OUTPUT (optional; default event_latest.jpg)
"""


def main() -> None:
    api_base_url = (os.getenv("API_BASE_URL") or "http://localhost:8000").rstrip("/")
    token = os.getenv("ACCESS_TOKEN") or "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI2OTI4NDIyYjhjOTkzM2Q5NDhjZmRjMjEiLCJlbWFpbCI6InVzZXJAZXhhbXBsZS5jb20iLCJpYXQiOjE3NjQ0MDEyNjYsImV4cCI6MTc2NDQwNDg2Nn0.pp8dxuHA6lv7DKqD9PfkAr6sZOtSEvCSTWKmOXa5iVQ"
    device_id = os.getenv("DEVICE_ID") or "DEV-790EECBE4CF2"
    agent_id = os.getenv("AGENT_ID") or "AG-5F0F5F40"
    output_prefix = os.getenv("OUTPUT") or "event"
    # If OUTPUT is provided and ends with .jpg, remove it for prefix
    if output_prefix.endswith(".jpg"):
        output_prefix = output_prefix[:-4]

    if not token or not device_id or not agent_id:
        raise SystemExit("Set ACCESS_TOKEN, DEVICE_ID, and AGENT_ID environment variables.")

    url = f"{api_base_url}/devices/{device_id}/agents/{agent_id}/events"
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch more events, e.g., up to 20 (adjust as desired)
    with httpx.Client(timeout=10) as client:
        resp = client.get(url, headers=headers, params={"limit": 20})
        if resp.status_code != 200:
            raise SystemExit(f"Failed to fetch events: {resp.status_code} {resp.text}")
        events = resp.json() or []
        if not events:
            print("No events found for this agent.")
            return

        saved = 0
        for idx, event in enumerate(events):
            b64 = event.get("frame_jpeg_b64")
            if not b64:
                print(f"Event {idx+1} (id={event.get('id')}) has no frame image attached; skipping.")
                continue
            try:
                img_bytes = base64.b64decode(b64)
            except Exception as exc:
                print(f"Invalid base64 image data for event {idx+1} (id={event.get('id')}): {exc}")
                continue
            output_fname = f"{output_prefix}_{idx+1}.jpg"
            with open(output_fname, "wb") as f:
                f.write(img_bytes)
            print(f"Saved event image {idx+1} to: {output_fname}")
            saved += 1

        if saved == 0:
            print("No images were saved from the available events.")
        else:
            print(f"Saved {saved} event images to local files.")


if __name__ == "__main__":
    main()
