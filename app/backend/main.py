import asyncio
import logging
import math
import os
import time
from pathlib import Path

import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

log = logging.getLogger("uvicorn.error")

HA_URL = os.environ["HA_URL"].rstrip("/")
HA_TOKEN = os.environ["HA_TOKEN"]
TTS_ENTITY = os.environ["TTS_ENTITY"]
SPEAKER_ENTITY = os.environ["SPEAKER_ENTITY"]
MESSAGES = {
    "almuerzo": os.getenv("MESSAGE_ALMUERZO", "¡Bajen a almorzar!"),
    "once": os.getenv("MESSAGE", "¡A tomar once!"),
    "compartir": os.getenv("MESSAGE_COMPARTIR", "¡Bajen a compartir!"),
}
TTS_LANGUAGE = os.getenv("TTS_LANGUAGE", "es")
COOLDOWN = float(os.getenv("COOLDOWN_SECONDS", "7"))
WAKE = float(os.getenv("WAKE_SECONDS", "3"))

if not HA_TOKEN:
    raise SystemExit("Falta HA_TOKEN en el archivo .env")

ASLEEP = ("off", "standby", "unknown")

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
lock = asyncio.Lock()
ready_at = 0.0


async def wake(ha: httpx.AsyncClient) -> None:
    """Conecta el grupo antes de hablar: dormido, suena el tono pero se pierde el mensaje."""
    try:
        response = await ha.post(
            "/api/services/media_player/turn_on", json={"entity_id": SPEAKER_ENTITY}
        )
        response.raise_for_status()
        for _ in range(16):
            state = await ha.get(f"/api/states/{SPEAKER_ENTITY}")
            if state.json()["state"] not in ASLEEP:
                break
            await asyncio.sleep(0.5)
    except httpx.HTTPError as error:
        log.warning("No se pudo despertar el grupo, se intenta hablar igual: %r", error)
    # Margen para que se sincronicen todos los altavoces del grupo.
    await asyncio.sleep(WAKE)


async def speak(message: str) -> None:
    async with httpx.AsyncClient(
        base_url=HA_URL,
        headers={"Authorization": f"Bearer {HA_TOKEN}"},
        timeout=20,
        trust_env=False,
    ) as ha:
        # HA responde 200 aunque la entidad no exista, así que se comprueba antes.
        for entity in (TTS_ENTITY, SPEAKER_ENTITY):
            state = await ha.get(f"/api/states/{entity}")
            state.raise_for_status()
            if state.json()["state"] == "unavailable":
                raise RuntimeError(f"{entity} no está disponible")
        # El último estado leído es el del grupo de altavoces.
        if state.json()["state"] in ASLEEP:
            await wake(ha)
        response = await ha.post(
            "/api/services/tts/speak",
            json={
                "entity_id": TTS_ENTITY,
                "media_player_entity_id": SPEAKER_ENTITY,
                "message": message,
                "language": TTS_LANGUAGE,
                "cache": True,
            },
        )
        response.raise_for_status()


@app.get("/api/health")
async def health() -> dict:
    return {"ok": True}


# La cabecera propia impide que otra página web dispare el anuncio.
@app.post("/api/announce/{name}")
async def announce(name: str, x_dinner_button: str | None = Header(default=None)):
    global ready_at
    if x_dinner_button != "1":
        raise HTTPException(403)
    if name not in MESSAGES:
        raise HTTPException(404)
    async with lock:
        wait = ready_at - time.monotonic()
        if wait > 0:
            return JSONResponse({"retry_after": math.ceil(wait)}, status_code=429)
        try:
            await speak(MESSAGES[name])
        except httpx.ReadTimeout:
            # Puede que sí haya sonado: se mantiene la espera para no duplicarlo.
            ready_at = time.monotonic() + COOLDOWN
            log.error("Home Assistant tardó demasiado en responder")
            return JSONResponse({"retry_after": math.ceil(COOLDOWN)}, status_code=504)
        except Exception as error:
            log.error("No se pudo anunciar: %r", error)
            raise HTTPException(502, "announce_failed")
        ready_at = time.monotonic() + COOLDOWN
    return {"retry_after": math.ceil(COOLDOWN)}


static = Path(__file__).parent / "static"
if static.is_dir():
    app.mount("/", StaticFiles(directory=static, html=True))
