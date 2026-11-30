"""M17 api.app: internal HTTP surface of the Python compute service. Only the Node gateway should call it."""
from __future__ import annotations

from fastapi import Body, FastAPI, HTTPException
from pydantic import BaseModel, Field

from v2.api import ask as ask_service
from v2.api import predict as predict_service
from v2.api import service


class Birth(BaseModel):
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    time: str = Field(pattern=r"^\d{2}:\d{2}(:\d{2})?$")
    tz: str
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    fold: int | None = None


class Place(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    tz: str


class Request(BaseModel):
    name: str | None = Field(default=None, max_length=80)  # shown to the user, never used in calculations
    birth: Birth
    query_time: str | None = None
    judgment_place: Place | None = None
    options: dict | None = None


class TimingRequest(Request):
    event: str
    window_days: int = 365
    lagna_place: dict | None = None


class PredictRequest(Request):
    years_ahead: int = Field(default=5, ge=1, le=10)
    past_years: int = Field(default=15, ge=0, le=40)


class AskRequest(Request):
    question: str = Field(min_length=1, max_length=500)
    lang: str = "hi"
    context_topics: list[str] = Field(default_factory=list, max_length=8)


app = FastAPI(title="jyotish-vigyan-compute", version="2.0.0")


def _run(fn, body: BaseModel):
    try:
        return fn(body.model_dump(exclude_none=True))
    except service.ApiError as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.get("/health")
def health():
    return {"ok": True, "ephemeris": "moshier", "events_served": service.APPROVED_EVENTS}


@app.post("/chart")
def chart(r: Request):
    return _run(service.chart, r)


@app.post("/kp")
def kp(r: Request):
    return _run(service.kp, r)


@app.post("/lal-kitab")
def lal_kitab(r: Request):
    return _run(service.lal_kitab, r)


@app.post("/timing")
def timing(r: TimingRequest):
    return _run(service.timing, r)


@app.post("/ask")
def ask(r: AskRequest):
    return _run(ask_service.ask, r)


@app.post("/predict")
def predict(r: PredictRequest):
    return _run(predict_service.predict, r)
