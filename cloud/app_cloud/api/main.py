from fastapi import FastAPI
from pathlib import Path
from dotenv import load_dotenv
from .routers.auth_router import router as auth_router
from .routers.user_router import router as user_router
from .routers.organization_router import router as organization_router
from .routers.device_router import router as device_router
from .routers.camera_router import router as camera_router
from .routers.chat_router import router as chat_router
from ..core.exception_handlers import register_exception_handlers


def create_application() -> FastAPI:
    # Ensure environment variables from .env are loaded (e.g., GROQ_API_KEY)
    env_path = Path(__file__).resolve().parent.parent / ".env"
    load_dotenv(env_path)
    application = FastAPI(title="Algo Vision - App Cloud Backend", version="1.0.0")
    register_exception_handlers(application)

    application.include_router(auth_router, prefix="/auth", tags=["Auth"])
    application.include_router(user_router, prefix="/users", tags=["Users"])
    application.include_router(organization_router, prefix="/organizations", tags=["Organizations"])
    application.include_router(device_router, prefix="/devices", tags=["Devices"])
    application.include_router(camera_router, prefix="/cameras", tags=["Cameras"])
    application.include_router(chat_router, prefix="/chat", tags=["Chat"])

    return application


app = create_application()


