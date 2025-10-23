import asyncio
import uuid
import aiohttp
import os
from fastapi import FastAPI, Form
from bring_api import Bring, BringItemOperation
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

# 🔧 Umgebung laden
load_dotenv()

BRING_EMAIL = os.getenv("BRING_EMAIL")
BRING_PASSWORD = os.getenv("BRING_PASSWORD")

app = FastAPI(title="Vorratsheld Bring-Integration")

# 🌐 CORS für Frontend erlauben
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Du kannst hier später deine Domain eintragen
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 🧠 Hilfsfunktion: Bring-Client erstellen und einloggen
async def get_bring():
    if not BRING_EMAIL or not BRING_PASSWORD:
        raise RuntimeError("❌ Bring!-Login-Daten fehlen (.env)")

    connector = aiohttp.TCPConnector(ssl=False)
    session = aiohttp.ClientSession(connector=connector)
    bring = Bring(session, BRING_EMAIL, BRING_PASSWORD)
    await bring.login()
    return bring, session

# 🧪 Test-Endpunkt
@app.get("/test_login")
async def test_login():
    try:
        bring, session = await get_bring()
        lists_response = await bring.load_lists()
        lists = lists_response.lists
        await session.close()

        if not lists:
            return {"error": "Keine Bring!-Listen gefunden."}

        return {"success": True, "listen": [l.name for l in lists]}
    except Exception as e:
        return {"error": str(e)}

# 🛒 Produkt hinzufügen
@app.post("/add")
async def add_item(name: str = Form(...), spec: str = Form("")):
    try:
        bring, session = await get_bring()
        lists_response = await bring.load_lists()
        lists = lists_response.lists
        if not lists:
            await session.close()
            return {"error": "Keine Bring!-Listen gefunden."}

        list_uuid = lists[0].listUuid

        item = {
            "itemId": name,
            "spec": spec,
            "uuid": str(uuid.uuid4())
        }

        await bring.batch_update_list(list_uuid, item, BringItemOperation.ADD)
        await session.close()

        return {"success": True, "item": name, "list": list_uuid}

    except Exception as e:
        return {"error": str(e)}
