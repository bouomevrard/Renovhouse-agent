# agent/providers/base.py — Classe de base pour les providers WhatsApp
# Généré par AgentKit

from abc import ABC, abstractmethod
from dataclasses import dataclass
from fastapi import Request


@dataclass
class MensajeEntrante:
    """Message normalisé — même format quel que soit le provider."""
    telefono: str       # Numéro de l'expéditeur
    texto: str          # Contenu du message
    mensaje_id: str     # ID unique du message
    es_propio: bool     # True si envoyé par l'agent (ignoré)


class ProveedorWhatsApp(ABC):
    """Interface que chaque provider WhatsApp doit implémenter."""

    @abstractmethod
    async def parsear_webhook(self, request: Request) -> list[MensajeEntrante]:
        """Extrait et normalise les messages du payload webhook."""
        ...

    @abstractmethod
    async def enviar_mensaje(self, telefono: str, mensaje: str) -> bool:
        """Envoie un message texte. Retourne True si succès."""
        ...

    async def validar_webhook(self, request: Request) -> dict | int | None:
        """Vérification GET du webhook (uniquement Meta). Retourne la réponse ou None."""
        return None
