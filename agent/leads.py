# agent/leads.py — Traitement des leads entrants depuis Google Sheets
# Généré par AgentKit

import logging
from dataclasses import dataclass

logger = logging.getLogger("agentkit")

# Prénoms féminins français courants
_PRENOMS_FEMININS = {
    "marie", "sophie", "julie", "laura", "emma", "lea", "léa", "clara",
    "alice", "lucie", "manon", "chloe", "chloé", "ines", "inès", "sarah",
    "pauline", "mathilde", "charlotte", "elise", "élise", "nathalie",
    "christine", "isabelle", "valerie", "valérie", "sandrine", "celine",
    "céline", "stephanie", "stéphanie", "virginie", "aurelie", "aurélie",
    "emilie", "émilie", "elodie", "élodie", "amelie", "amélie", "marine",
    "laure", "claire", "margot", "anais", "anaïs", "justine", "marion",
    "melanie", "mélanie", "audrey", "estelle", "florence", "veronique",
    "véronique", "patricia", "sylvie", "martine", "catherine", "nicole",
    "monique", "brigitte", "francoise", "françoise", "anne", "helene",
    "hélène", "beatrice", "béatrice", "delphine", "vanessa", "jessica",
    "jennifer", "alexandra", "alexia", "jade", "zoe", "zoé", "leonie",
    "léonie", "eva", "luna", "iris", "rose", "lola", "nina", "lisa",
    "sara", "fatima", "amina", "samira", "khadija", "yasmine", "nadia",
    "leila", "leïla", "rania", "elena", "lena", "léna", "mia", "aya",
    "aicha", "aïcha", "hafsa", "imane", "sonia", "laetitia", "laëtitia",
    "cecile", "cécile", "caroline", "nadine", "annie", "josiane", "liliane",
    "michele", "michèle", "eloise", "éloïse", "louane", "eva", "oceane",
    "océane", "lise", "valentine", "victoire", "capucine", "clementine",
    "clémentine", "eugenie", "eugénie", "constance", "leonore", "leonore",
}

# Prénoms masculins français courants
_PRENOMS_MASCULINS = {
    "pierre", "paul", "jean", "louis", "francois", "françois", "michel",
    "patrick", "philippe", "jacques", "alain", "bernard", "marc", "didier",
    "thierry", "christophe", "nicolas", "antoine", "guillaume", "maxime",
    "thomas", "alexandre", "alexis", "julien", "kevin", "mathieu", "romain",
    "vincent", "david", "laurent", "olivier", "emmanuel", "sebastien",
    "sébastien", "frederic", "frédéric", "stephane", "stéphane", "pascal",
    "luc", "rene", "rené", "robert", "henri", "gerard", "gérard", "daniel",
    "andre", "andré", "maurice", "roger", "georges", "raymond", "serge",
    "guy", "gilles", "xavier", "yannick", "yann", "benoit", "benoît",
    "cyril", "franck", "hugo", "theo", "théo", "lucas", "noah", "noe",
    "noé", "ethan", "raphael", "raphaël", "matteo", "enzo", "nathan",
    "axel", "liam", "tom", "leo", "léo", "arthur", "clement", "clément",
    "florian", "baptiste", "tristan", "gabriel", "adrien", "remi", "rémi",
    "damien", "fabien", "eric", "éric", "boris", "cedric", "cédric",
    "simon", "quentin", "loic", "loïc", "dylan", "robin", "edouard",
    "édouard", "charles", "victor", "oscar", "luca", "matteo", "matéo",
    "yassin", "mehdi", "karim", "mohamed", "ahmed", "khalid", "bilal",
    "adam", "samir", "rachid", "arnaud", "fabrice", "gerald", "gérald",
    "herve", "hervé", "patrice", "regis", "régis", "renaud", "sylvain",
    "tanguy", "thibault", "thibaut", "valentin", "willy", "zachary",
    "felix", "félix", "gauthier", "jordan", "killian", "lenny", "mael",
    "maël", "timothe", "timothé", "titouan", "ulysse", "william",
}


def detecter_genre(prenom: str) -> str:
    """
    Détecte le genre à partir du prénom.
    Retourne "masculin", "feminin" ou "neutre".
    """
    prenom_norm = prenom.lower().strip().split()[0]  # Prendre le premier prénom seulement
    if prenom_norm in _PRENOMS_FEMININS:
        return "feminin"
    if prenom_norm in _PRENOMS_MASCULINS:
        return "masculin"
    return "neutre"


@dataclass
class Lead:
    """Données d'un prospect reçues depuis Google Sheets via Apps Script."""
    prenom: str
    nom: str
    whatsapp: str
    email: str = ""
    code_postal: str = ""
    type_logement: str = ""
    statut: str = ""
    age_logement: str = ""
    chauffage_actuel: str = ""
    foyer: str = ""
    revenus: str = ""
    score_lead: str = ""
    aide_estimee: str = ""
    eligible: str = ""

    @classmethod
    def depuis_dict(cls, data: dict) -> "Lead":
        return cls(
            prenom=data.get("prenom", "").strip(),
            nom=data.get("nom", "").strip(),
            whatsapp=data.get("whatsapp", "").strip(),
            email=data.get("email", "").strip(),
            code_postal=data.get("code_postal", "").strip(),
            type_logement=data.get("type_logement", "").strip(),
            statut=data.get("statut", "").strip(),
            age_logement=data.get("age_logement", "").strip(),
            chauffage_actuel=data.get("chauffage_actuel", "").strip(),
            foyer=data.get("foyer", "").strip(),
            revenus=data.get("revenus", "").strip(),
            score_lead=data.get("score_lead", "").strip(),
            aide_estimee=data.get("aide_estimee", "").strip(),
            eligible=data.get("eligible", "").strip(),
        )

    def est_eligible(self) -> bool:
        return self.eligible.lower() in ("oui", "yes", "true", "1")

    def est_valide(self) -> bool:
        return bool(self.prenom and self.whatsapp)


def composer_messages_initiaux(lead: Lead) -> list[str]:
    """
    Compose les 3 messages d'introduction obligatoires de Sophie.
    Le 3e message accorde le genre selon le prénom du prospect.
    """
    genre = detecter_genre(lead.prenom)

    # Accord du participe dans le message 3
    if genre == "feminin":
        interesse = "intéressée"
    else:
        interesse = "intéressé"

    return [
        f"Bonjour {lead.prenom},",
        "Je suis Sophie, conseillère chez Renov'House.",
        (
            f"Après étude de votre profil suite à votre récente demande "
            f"au sujet de la rénovation énergétique, vous êtes éligible à des aides "
            f"significatives de l'État. Vous êtes toujours {interesse} ?"
        ),
    ]
