from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from app.auth import verify_credentials
from app.exceptions import (
    ExternalPlaceNotFoundError,
    PlaceAlreadyInProjectError,
    PlaceNotFoundError,
    ProjectHasVisitedPlacesError,
    ProjectNotFoundError,
    ProjectPlaceLimitExceededError,
)
from app.routes import places, projects

app = FastAPI(
    title="Travel Planner API",
    version="1.0.0",
    dependencies=[Depends(verify_credentials)],
)

app.include_router(projects.router, prefix="/api/v1")
app.include_router(places.router, prefix="/api/v1")


@app.exception_handler(ProjectNotFoundError)
async def project_not_found_handler(request: Request, exc: ProjectNotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(PlaceNotFoundError)
async def place_not_found_handler(request: Request, exc: PlaceNotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ProjectHasVisitedPlacesError)
async def project_has_visited_places_handler(request: Request, exc: ProjectHasVisitedPlacesError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(ExternalPlaceNotFoundError)
async def external_place_not_found_handler(request: Request, exc: ExternalPlaceNotFoundError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(ProjectPlaceLimitExceededError)
async def project_place_limit_exceeded_handler(request: Request, exc: ProjectPlaceLimitExceededError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(PlaceAlreadyInProjectError)
async def place_already_in_project_handler(request: Request, exc: PlaceAlreadyInProjectError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})
