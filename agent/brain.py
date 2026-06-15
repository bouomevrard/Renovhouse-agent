# agent/brain.py — Cerveau de l'agent : connexion avec OpenAI API
# Généré par AgentKit (adapté pour OpenAI)

import os
import json
import yaml
import logging
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("agentkit")

client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Prompt système interne pour détecter la confirmation de RDV
_DETECTION_RDV_PROMPT = """
Tu analyses le dernier message d'un prospect pour détecter s'il confirme un créneau de rendez-vous téléphonique.

Retourne UNIQUEMENT un JSON valide avec ce format :
{
  "rdv_confirme": true ou false,
  "creneau": "le créneau mentionné par le prospect, ou null si non détecté"
}

Exemples de confirmations : "oui maintenant", "je suis dispo ce soir", "appelez-moi demain matin",
"ok pour 14h", "vous pouvez m'appeler", "je suis libre maintenant", "ok", "oui" en réponse à une proposition d'appel.
"""


def cargar_config_prompts() -> dict:
    """Lit toute la configuration depuis config/prompts.yaml."""
    try:
        with open("config/prompts.yaml", "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        logger.error("config/prompts.yaml introuvable")
        return {}


def cargar_system_prompt() -> str:
    config = cargar_config_prompts()
    return config.get("system_prompt", "Vous êtes un assistant utile. Répondez en français.")


def obtener_mensaje_error() -> str:
    config = cargar_config_prompts()
    return config.get("error_message", "Je suis désolée, je rencontre un problème technique. Merci de réessayer.")


def obtener_mensaje_fallback() -> str:
    config = cargar_config_prompts()
    return config.get("fallback_message", "Je n'ai pas bien compris votre message. Pourriez-vous le reformuler ?")


async def detecter_confirmation_rdv(message_prospect: str, dernier_message_sophie: str) -> dict:
    """
    Détecte si le prospect vient de confirmer un créneau de RDV téléphonique.

    Retourne {"rdv_confirme": bool, "creneau": str | None}
    """
    try:
        contexte = (
            f"Dernier message de Sophie : {dernier_message_sophie}\n"
            f"Réponse du prospect : {message_prospect}"
        )
        response = await client.chat.completions.create(
            model="gpt-4o",
            max_tokens=100,
            temperature=0,
            messages=[
                {"role": "system", "content": _DETECTION_RDV_PROMPT},
                {"role": "user", "content": contexte},
            ],
        )
        contenu = response.choices[0].message.content.strip()
        return json.loads(contenu)
    except Exception as e:
        logger.error(f"Erreur détection RDV : {e}")
        return {"rdv_confirme": False, "creneau": None}


async def generar_respuesta(mensaje: str, historial: list[dict]) -> str:
    """
    Génère une réponse via OpenAI API (gpt-4o).

    Args:
        mensaje: Le nouveau message du client
        historial: Liste des messages précédents [{"role": "user/assistant", "content": "..."}]

    Returns:
        La réponse générée par le modèle
    """
    if not mensaje or len(mensaje.strip()) < 2:
        return obtener_mensaje_fallback()

    system_prompt = cargar_system_prompt()

    mensajes = [{"role": "system", "content": system_prompt}]
    for msg in historial:
        mensajes.append({"role": msg["role"], "content": msg["content"]})
    mensajes.append({"role": "user", "content": mensaje})

    try:
        response = await client.chat.completions.create(
            model="gpt-4o",
            max_tokens=1024,
            messages=mensajes
        )
        respuesta = response.choices[0].message.content
        logger.info(f"Réponse générée ({response.usage.prompt_tokens} in / {response.usage.completion_tokens} out)")
        return respuesta

    except Exception as e:
        logger.error(f"Erreur OpenAI API : {e}")
        return obtener_mensaje_error()
