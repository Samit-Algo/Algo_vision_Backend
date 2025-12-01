import asyncio
import httpx
import time

API_BASE_URL = "http://localhost:8000"   # Cloud API base URL

DEVICE_ID = "DEV-790EECBE4CF2"                 # Replace after register_request
DEVICE_TOKEN = "iF3MNtNx5jVDtacCmwlPZjMPROhSu8O1Om-3WEaFnqc"  # Replace after register_request

async def activate_device():
    print("Activating device on cloud...")
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(
            f"{API_BASE_URL}/devices/activate",
            json={
                "device_id": DEVICE_ID,
                "device_token": DEVICE_TOKEN
            }
        )
    print("Activation Response:", response.status_code, response.text)


async def fetch_configuration():
    print("\nFetching configuration from cloud...")
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(
            f"{API_BASE_URL}/devices/{DEVICE_ID}/configuration",
            params={"device_token": DEVICE_TOKEN}   # validate device
        )

    if response.status_code == 200:
        config = response.json()
        print("Device Configuration:")
        print(config)
        return config
    else:
        print("Failed to fetch configuration:", response.text)
        return None


async def main_loop():
    await activate_device()
    print("Device activated. Starting configuration sync...")

    while True:
        await fetch_configuration()
        await asyncio.sleep(10)  # fetch config every 10s


if __name__ == "__main__":
    try:
        asyncio.run(main_loop())
    except KeyboardInterrupt:
        print("Stopped Jetson client.")
