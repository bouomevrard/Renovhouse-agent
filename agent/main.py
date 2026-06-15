# agent/main.py — Serveur FastAPI + Webhook WhatsApp
# Généré par AgentKit

import os
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, Header, BackgroundTasks
from fastapi.responses import PlainTextResponse
from dotenv import load_dotenv

from agent.brain import generar_respuesta, detecter_confirmation_rdv
from agent.memory import (
    inicializar_db,
    guardar_mensaje,
    obtener_historial,
    guardar_metadatos_lead,
    obtener_metadatos_lead,
    marcar_rdv_notificado,
    rdv_ya_notificado,
)
from agent.providers import obtener_proveedor
from agent.leads import Lead, composer_messages_initiaux
from agent.tools import notifier_responsable

load_dotenv()

ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
log_level = logging.DEBUG if ENVIRONMENT == "development" else logging.INFO
logging.basicConfig(level=log_level)
logger = logging.getLogger("agentkit")

proveedor = obtener_proveedor()
PORT = int(os.getenv("PORT", 8000))


@asynccontextmanager
async def lifespan(app: FastAPI):
    await inicializar_db()
    logger.info("Base de données initialisée")
    logger.info(f"Serveur AgentKit démarré sur le port {PORT}")
    logger.info(f"Provider WhatsApp : {proveedor.__class__.__name__}")
    yield


app = FastAPI(
    title="AgentKit — Agent WhatsApp IA (Renov'House)",
    version="1.0.0",
    lifespan=lifespan
)


async def _envoyer_messages_initiaux(lead: Lead):
    """
    Envoie les 3 messages d'introduction de Sophie avec un délai naturel entre chaque,
    puis sauvegarde les métadonnées du lead pour la notification RDV ultérieure.
    """
    messages = composer_messages_initiaux(lead)
    for i, message in enumerate(messages):
        if i > 0:
            await asyncio.sleep(2)
        succes = await proveedor.enviar_mensaje(lead.whatsapp, message)
        if succes:
            await guardar_mensaje(lead.whatsapp, "assistant", message)
            logger.info(f"Message {i + 1}/3 envoyé à {lead.whatsapp}")
        else:
            logger.error(f"Échec envoi message {i + 1}/3 à {lead.whatsapp}")

    # Sauvegarder les données du lead pour la notification RDV
    await guardar_metadatos_lead(lead.whatsapp, {
        "prenom": lead.prenom,
        "nom": lead.nom,
        "whatsapp": lead.whatsapp,
        "code_postal": lead.code_postal,
        "type_logement": lead.type_logement,
        "chauffage_actuel": lead.chauffage_actuel,
        "aide_estimee": lead.aide_estimee,
    })


@app.get("/")
async def health_check():
    return {"status": "ok", "service": "agentkit", "agent": "Sophie — Renov'House"}


@app.get("/webhook")
async def webhook_verificacion(request: Request):
    resultado = await proveedor.validar_webhook(request)
    if resultado is not None:
        return PlainTextResponse(str(resultado))
    return {"status": "ok"}


@app.post("/webhook")
async def webhook_handler(request: Request):
    """
    Reçoit les messages WhatsApp.
    Génère la réponse de Sophie et détecte si le prospect confirme un RDV.
    """
    try:
        mensajes = await proveedor.parsear_webhook(request)

        for msg in mensajes:
            if msg.es_propio or not msg.texto:
                continue

            logger.info(f"Message de {msg.telefono} : {msg.texto}")

            historial = await obtener_historial(msg.telefono)

            # Dernier message de Sophie (pour contextualiser la détection de RDV)
            dernier_sophie = next(
                (m["content"] for m in reversed(historial) if m["role"] == "assistant"),
                ""
            )

            # Générer la réponse de Sophie
            respuesta = await generar_respuesta(msg.texto, historial)

            # Sauvegarder les échanges
            await guardar_mensaje(msg.telefono, "user", msg.texto)
            await guardar_mensaje(msg.telefono, "assistant", respuesta)

            # Envoyer la réponse au prospect
            await proveedor.enviar_mensaje(msg.telefono, respuesta)
            logger.info(f"Réponse à {msg.telefono} : {respuesta}")

            # Détecter si le prospect confirme un créneau de RDV
            deja_notifie = await rdv_ya_notificado(msg.telefono)
            if not deja_notifie:
                detection = await detecter_confirmation_rdv(msg.texto, dernier_sophie)
                if detection.get("rdv_confirme"):
                    creneau = detection.get("creneau") or "non précisé"
                    metadatos = await obtener_metadatos_lead(msg.telefono)
                    if metadatos:
                        await notifier_responsable(
                            prenom=metadatos.get("prenom", ""),
                            nom=metadatos.get("nom", ""),
                            whatsapp=metadatos.get("whatsapp", msg.telefono),
                            code_postal=metadatos.get("code_postal", ""),
                            type_logement=metadatos.get("type_logement", ""),
                            chauffage_actuel=metadatos.get("chauffage_actuel", ""),
                            aide_estimee=metadatos.get("aide_estimee", ""),
                            creneau=creneau,
                        )
                        await marcar_rdv_notificado(msg.telefono)
                        logger.info(f"Notification RDV envoyée pour {msg.telefono} - créneau : {creneau}")

        return {"status": "ok"}

    except Exception as e:
        logger.error(f"Erreur dans le webhook : {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/nuevo-lead")
async def nuevo_lead(
    request: Request,
    background_tasks: BackgroundTasks,
    x_webhook_secret: str | None = Header(default=None),
):
    """
    Reçoit un nouveau lead depuis Google Apps Script.
    Envoie les 3 messages d'introduction si le prospect est éligible.
    """
    webhook_secret = os.getenv("WEBHOOK_SECRET", "")
    if webhook_secret and x_webhook_secret != webhook_secret:
        logger.warning("Tentative d'accès à /nuevo-lead avec un secret invalide")
        raise HTTPException(status_code=401, detail="Secret webhook invalide")

    try:
        data = await request.json()
        lead = Lead.depuis_dict(data)

        if not lead.est_valide():
            return {"status": "ignore", "raison": "prénom ou numéro WhatsApp manquant"}

        if not lead.est_eligible():
            logger.info(f"Lead non éligible ignoré : {lead.prenom} {lead.nom}")
            return {"status": "ignore", "raison": "prospect non éligible"}

        logger.info(f"Nouveau lead éligible : {lead.prenom} {lead.nom} ({lead.whatsapp})")
        background_tasks.add_task(_envoyer_messages_initiaux, lead)

        return {"status": "ok", "message": "3 messages en cours d'envoi", "destinataire": lead.whatsapp}

    except Exception as e:
        logger.error(f"Erreur dans /nuevo-lead : {e}")
        raise HTTPException(status_code=500, detail=str(e))
