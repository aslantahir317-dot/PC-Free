from __future__ import annotations

import io
import os
import secrets
import threading
import time
from typing import Literal

import pyautogui
from fastapi import Depends, FastAPI, Header, HTTPException, Response
from PIL import Image
from pydantic import BaseModel, Field

from robo_learning import choose_action, load_state, record, save_state

app = FastAPI(title="ROBO BOT for PC-Free", version="0.3.0")
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.08
API_KEY = os.getenv("ROBO_BOT_API_KEY", "")
ALLOWED_KEYS = {"w","a","s","d","space","shift","ctrl","alt","up","down","left","right","e","f","q","r","1","2","3","4","5"}
stop_event = threading.Event()
runtime = {"running": False, "steps": 0, "last_result": "idle"}
runtime_lock = threading.Lock()


def require_key(x_api_key: str | None = Header(default=None)):
    if not API_KEY:
        raise HTTPException(503, "ROBO_BOT_API_KEY is not configured")
    if not x_api_key or not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(401, "Invalid API key")


class Action(BaseModel):
    type: Literal["key_down","key_up","press","mouse_move","mouse_click","wait"]
    key: str | None = None
    x: int | None = Field(default=None, ge=0, le=10000)
    y: int | None = Field(default=None, ge=0, le=10000)
    button: Literal["left","right","middle"] = "left"
    seconds: float = Field(default=0.2, ge=0, le=3)


class RunRequest(BaseModel):
    max_steps: int = Field(default=20, ge=1, le=100)
    interval_seconds: float = Field(default=0.5, ge=0.25, le=2.0)


def screenshot() -> Image.Image:
    try:
        return pyautogui.screenshot()
    except Exception as exc:
        raise HTTPException(503, f"Desktop capture unavailable: {type(exc).__name__}") from exc


def execute(command: dict):
    kind = command["type"]
    if kind in {"key_down","key_up","press"}:
        key = str(command.get("key") or "").lower()
        if key not in ALLOWED_KEYS:
            raise HTTPException(400, "Key is not allowed")
        if kind == "key_down": pyautogui.keyDown(key)
        elif kind == "key_up": pyautogui.keyUp(key)
        else: pyautogui.press(key)
    elif kind == "mouse_move":
        x, y = command.get("x"), command.get("y")
        width, height = pyautogui.size()
        if not isinstance(x,int) or not isinstance(y,int) or x >= width or y >= height:
            raise HTTPException(400, "Mouse coordinates are outside the desktop")
        pyautogui.moveTo(x,y,duration=0.15)
    elif kind == "mouse_click":
        pyautogui.click(button=command.get("button","left"))
    elif kind == "wait":
        time.sleep(command.get("seconds",0.2))


def worker(max_steps: int, interval: float):
    try:
        for i in range(max_steps):
            if stop_event.is_set():
                runtime["last_result"] = "stopped_by_user"
                break
            match = choose_action(screenshot())
            if match is None:
                runtime["last_result"] = "no_confident_visual_match"
                break
            execute(match["action"])
            runtime["steps"] = i + 1
            runtime["last_result"] = "running"
            if stop_event.wait(interval):
                runtime["last_result"] = "stopped_by_user"
                break
        else:
            runtime["last_result"] = "step_limit_reached"
    except Exception as exc:
        runtime["last_result"] = f"stopped_on_error:{type(exc).__name__}"
    finally:
        runtime["running"] = False


@app.get("/health")
def health():
    return {"status":"ok","service":"ROBO BOT for PC-Free","version":"0.3.0"}


@app.get("/screen", dependencies=[Depends(require_key)])
def screen():
    out = io.BytesIO()
    screenshot().save(out, format="PNG")
    return Response(out.getvalue(), media_type="image/png")


@app.post("/action", dependencies=[Depends(require_key)])
def action(command: Action):
    before = screenshot() if load_state().get("recording") else None
    payload = command.model_dump()
    execute(payload)
    if before is not None and command.type in {"key_down","key_up","press"}:
        record(before,payload)
    return {"ok":True,"action":command.type,"recorded":before is not None}


@app.post("/demo/start", dependencies=[Depends(require_key)])
def demo_start():
    state=load_state(); state["recording"]=True; save_state(state)
    return {"ok":True,"recording":True,"note":"Only keyboard actions sent through /action are recorded."}


@app.post("/demo/stop", dependencies=[Depends(require_key)])
def demo_stop():
    state=load_state(); state["recording"]=False; save_state(state)
    return {"ok":True,"recording":False,"samples":state.get("samples",0)}


@app.get("/agent/status", dependencies=[Depends(require_key)])
def status():
    state=load_state()
    return {"recording":state.get("recording",False),"samples":state.get("samples",0),**runtime}


@app.post("/agent/run", dependencies=[Depends(require_key)])
def run(request: RunRequest):
    if load_state().get("recording"):
        raise HTTPException(409,"Stop demonstration recording first")
    with runtime_lock:
        if runtime["running"]:
            raise HTTPException(409,"Agent is already running")
        stop_event.clear()
        runtime.update({"running":True,"steps":0,"last_result":"starting"})
        threading.Thread(target=worker,args=(request.max_steps,request.interval_seconds),daemon=True).start()
    return {"ok":True,"started":True,"max_steps":request.max_steps}


@app.post("/agent/stop", dependencies=[Depends(require_key)])
def stop():
    stop_event.set()
    return {"ok":True,"stop_requested":True}


@app.post("/agent/step", dependencies=[Depends(require_key)])
def step():
    if load_state().get("recording"):
        raise HTTPException(409,"Stop demonstration recording first")
    match=choose_action(screenshot())
    if match is None:
        return {"ok":False,"executed":False,"decision":"no_confident_match"}
    execute(match["action"])
    return {"ok":True,"executed":True,"distance":match["distance"],"action":match["action"]}
