from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .agent import router as agent_router
from .assisted import input_problem
from .demo_media import router as demo_media_router
from .artifacts import router as artifact_router
from .inference import router as inference_router
from .intent_model import router as intent_model_router
from .knowledge.api import lifespan, router as knowledge_router
from .neural_policy import router as neural_policy_router
from .evidence_experiment import router as evidence_experiment_router
from .ave import router as ave_router
from .local import model_status, system_info
from .planner import router as planner_router
from .repositories import router as repository_router
from .meetings import router as meeting_router
from .screencoach import router as screen_router
from .templates import router as template_router
from .schemas import Capability, Health, ModelStatus, Settings, SystemInfo

settings = Settings()
app = FastAPI(title=settings.name, version=settings.version, docs_url=None, redoc_url=None, lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
app.include_router(inference_router)
app.include_router(demo_media_router)
app.include_router(intent_model_router)
app.include_router(neural_policy_router)
app.include_router(evidence_experiment_router)
app.include_router(ave_router)
app.include_router(knowledge_router)
app.include_router(repository_router)
app.include_router(meeting_router)
app.include_router(agent_router)
app.include_router(planner_router)
app.include_router(artifact_router)
app.include_router(screen_router)
app.include_router(template_router)
app.mount("/docs-assets", StaticFiles(directory=Path(__file__).parent / "static"), name="docs-assets")
prefix = "/api/v1"


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    if request.url.path.rstrip('/') in {f'{prefix}/agent/assisted-preview', f'{prefix}/agent/assisted-runs'}:
        return JSONResponse({'detail': input_problem(error).model_dump()}, status_code=422)
    return await request_validation_exception_handler(request, error)

MODULES = {
    "meeting-flow": "MeetingFlow", "screen-coach": "ScreenCoach",
    "github": "GitHub Intelligence", "architecture": "Architecture Analyzer",
    "action-agent": "Action Agent", "documents": "Document Intelligence",
    "memory": "Intelligent Memory", "teach-once": "Teach Once",
    "artifact-studio": "Artifact Studio", "smart-engine": "Smart AI Engine",
}


@app.get("/docs", include_in_schema=False)
def api_docs():
    return get_swagger_ui_html(
        openapi_url="/openapi.json", title="ACTOVYN API",
        swagger_js_url="/docs-assets/swagger-ui-bundle.js",
        swagger_css_url="/docs-assets/swagger-ui.css",
        swagger_favicon_url="data:,",
        swagger_ui_parameters={"validatorUrl": None},
    )


@app.get("/", include_in_schema=False)
@app.get(f"{prefix}/health", response_model=Health)
def health() -> Health:
    return Health(name=settings.name, version=settings.version, timestamp=datetime.now(UTC))


@app.get(f"{prefix}/system/info", response_model=SystemInfo)
def system() -> SystemInfo:
    return system_info()


@app.get(f"{prefix}/models/status", response_model=ModelStatus)
def models() -> ModelStatus:
    return model_status()


@app.get(f"{prefix}/capabilities", response_model=list[Capability])
def capabilities() -> list[Capability]:
    return [
        Capability(id="workspace", name="Workspace", status="available"),
        Capability(id="vyn-guide", name="VYN local guide", status="available"),
        Capability(id="local-ai", name="Local AI command runner", status="available"),
        *(Capability(id=key, name=name, status="available") for key, name in MODULES.items()),
    ]
