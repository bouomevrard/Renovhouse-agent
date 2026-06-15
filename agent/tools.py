# agent/tools.py — Outils métier de l'agent Sophie (Renov'House)
# Généré par AgentKit

import os
import yaml
import logging
import base64
import httpx
from datetime import datetime

logger = logging.getLogger("agentkit")


def cargar_info_negocio() -> dict:
    """Charge les informations du business depuis business.yaml."""
    try:
        with open("config/business.yaml", "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        logger.error("config/business.yaml introuvable")
        return {}


def obtener_horario() -> dict:
    """Retourne les horaires d'ouverture du business."""
    info = cargar_info_negocio()
    return {
        "horario": info.get("negocio", {}).get("horario", "Non disponible"),
        "esta_abierto": True,  # À calculer selon l'heure actuelle et les horaires
    }


def buscar_en_knowledge(consulta: str) -> str:
    """Recherche des informations pertinentes dans les fichiers /knowledge."""
    resultados = []
    knowledge_dir = "knowledge"

    if not os.path.exists(knowledge_dir):
        return "Aucun fichier de connaissance disponible."

    for archivo in os.listdir(knowledge_dir):
        ruta = os.path.join(knowledge_dir, archivo)
        if archivo.startswith(".") or not os.path.isfile(ruta):
            continue
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                contenido = f.read()
                if consulta.lower() in contenido.lower():
                    resultados.append(f"[{archivo}]: {contenido[:500]}")
        except (UnicodeDecodeError, IOError):
            continue

    if resultados:
        return "\n---\n".join(resultados)
    return "Je n'ai pas trouvé d'information spécifique à ce sujet dans mes fichiers."


def calificar_lead(respuestas: dict) -> str:
    """
    Qualifie un lead selon ses réponses.

    Args:
        respuestas: {"es_propietario": bool, "tipo_trabajo": str, "urgencia": str}

    Returns:
        Niveau de qualification : "alta", "media" ou "baja"
    """
    puntos = 0

    if respuestas.get("es_propietario"):
        puntos += 3

    tipo = respuestas.get("tipo_trabajo", "").lower()
    if any(t in tipo for t in ["pompe", "isolation", "combles", "rénovation globale"]):
        puntos += 2

    urgencia = respuestas.get("urgencia", "").lower()
    if "urgent" in urgencia or "rapide" in urgencia or "maintenant" in urgencia:
        puntos += 1

    if puntos >= 5:
        return "alta"
    elif puntos >= 3:
        return "media"
    return "baja"


def registrar_lead(telefono: str, nombre: str, interes: str) -> dict:
    """
    Enregistre un lead qualifié.

    Returns:
        Confirmation avec les informations enregistrées
    """
    logger.info(f"Nouveau lead enregistré — {telefono} | {nombre} | {interes}")
    return {
        "status": "enregistré",
        "telefono": telefono,
        "nombre": nombre,
        "interes": interes,
        "fecha": datetime.utcnow().isoformat(),
        "prochaine_etape": "Visite gratuite à domicile"
    }


async def notifier_responsable(
    prenom: str,
    nom: str,
    whatsapp: str,
    code_postal: str,
    type_logement: str,
    chauffage_actuel: str,
    aide_estimee: str,
    creneau: str,
) -> bool:
    """
    Envoie une notification WhatsApp au responsable Renov'House
    dès qu'un prospect confirme un créneau de RDV.

    Le numéro du responsable est configuré dans .env (RESPONSABLE_WHATSAPP).
    """
    numero_responsable = os.getenv("RESPONSABLE_WHATSAPP", "+33618083361")
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    phone_number = os.getenv("TWILIO_PHONE_NUMBER")

    if not all([account_sid, auth_token, phone_number]):
        logger.warning("Variables Twilio manquantes, notification responsable impossible")
        return False

    message = (
        f"LEAD CHAUD - Renov'House\n\n"
        f"{prenom} {nom}\n"
        f"Tel : {whatsapp}\n"
        f"CP : {code_postal}\n"
        f"Logement : {type_logement} - {chauffage_actuel}\n"
        f"Aide estimee : {aide_estimee}\n"
        f"Disponible : {creneau}\n\n"
        f"A appeler rapidement !"
    )

    url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
    auth = base64.b64encode(f"{account_sid}:{auth_token}".encode()).decode()

    try:
        async with httpx.AsyncClient() as client:
            r = await client.post(
                url,
                headers={"Authorization": f"Basic {auth}"},
                data={
                    "From": f"whatsapp:{phone_number}",
                    "To": f"whatsapp:{numero_responsable}",
                    "Body": message,
                },
            )
            if r.status_code == 201:
                logger.info(f"Notification responsable envoyée pour {prenom} {nom}")
                return True
            else:
                logger.error(f"Échec notification responsable : {r.status_code} - {r.text}")
                return False
    except Exception as e:
        logger.error(f"Exception notification responsable : {e}")
        return False


def solicitar_visita(telefono: str, disponibilidad: str) -> dict:
    """
    Enregistre une demande de visite gratuite.

    Returns:
        Confirmation de la demande de visite
    """
    logger.info(f"Demande de visite — {telefono} | Disponibilité : {disponibilidad}")
    return {
        "status": "demande_enregistree",
        "telefono": telefono,
        "disponibilidad": disponibilidad,
        "mensaje": (
            "Votre demande de visite gratuite a bien été enregistrée. "
            "Un de nos conseillers vous contactera dans les 24 heures ouvrées "
            "pour confirmer le rendez-vous."
        )
    }
