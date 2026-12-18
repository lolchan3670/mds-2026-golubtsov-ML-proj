import json
import os
from time import perf_counter
from uuid import uuid4

import joblib
from fastapi import FastAPI, Request

from model import Scores, predict

app = FastAPI()
version = os.getenv("MODEL_VERSION", "v2")
model = joblib.load(f"{version}.joblib")


@app.middleware("http")
async def log_request(request: Request, call_next):
    start = perf_counter()
    request.state.id = uuid4().hex
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = request.state.id
        return response
    finally:
        print(json.dumps(dict(request_id=request.state.id, version=version, status=status,
                              route=request.scope["route"].path if "route" in request.scope else "unknown",
                              bytes=request.headers.get("content-length", "unknown"),
                              result=getattr(request.state, "result", None),
                              ms=round((perf_counter() - start) * 1000, 3))), flush=True)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/version")
def get_version():
    return {"version": version}


@app.post("/predict")
def recommendation(scores: Scores, request: Request):
    request.state.result = predict(model, scores)
    return {"repeat": request.state.result, "version": version, "request_id": request.state.id}
