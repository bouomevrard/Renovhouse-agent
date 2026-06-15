/**
 * Google Apps Script — Renov'House × AgentKit
 *
 * Ce script surveille le Google Sheet et envoie automatiquement
 * les nouveaux prospects éligibles à Sophie (agent WhatsApp IA).
 *
 * INSTALLATION :
 * 1. Dans ton Google Sheet → Extensions → Apps Script
 * 2. Colle ce code, remplace SERVER_URL et WEBHOOK_SECRET
 * 3. Sauvegarde (Ctrl+S)
 * 4. Ajoute un déclencheur : Exécuter → envoyerLeadEligible
 *    → Déclencheurs → + Ajouter un déclencheur
 *    → Fonction : envoyerLeadEligible
 *    → Source : À partir du classeur
 *    → Type : En cas de modification
 * 5. Autorise les permissions demandées
 */

// ─── CONFIGURATION ────────────────────────────────────────────────
const SERVER_URL = "https://TON-APP.up.railway.app/nuevo-lead"; // À remplacer après le deploy
const WEBHOOK_SECRET = "renov-house-secret-2026";               // Doit correspondre à .env

// Ordre des colonnes dans le sheet (commence à 1)
const COL = {
  DATE:             1,
  PRENOM:           2,
  NOM:              3,
  WHATSAPP:         4,
  EMAIL:            5,
  CODE_POSTAL:      6,
  TYPE_LOGEMENT:    7,
  STATUT:           8,
  AGE_LOGEMENT:     9,
  CHAUFFAGE_ACTUEL: 10,
  FOYER:            11,
  REVENUS:          12,
  SCORE_LEAD:       13,
  AIDE_ESTIMEE:     14,
  ELIGIBLE:         15,
};

// Colonne qui indique si le message a déjà été envoyé (évite les doublons)
// Ajoute une colonne "WhatsApp Envoyé" à la fin de ton sheet
const COL_ENVOYE = 16;
// ──────────────────────────────────────────────────────────────────


function envoyerLeadEligible() {
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
  const donnees = sheet.getDataRange().getValues();

  // Parcourir toutes les lignes (skip header ligne 1)
  for (let i = 1; i < donnees.length; i++) {
    const ligne = donnees[i];

    const eligible = String(ligne[COL.ELIGIBLE - 1]).trim().toLowerCase();
    const dejaEnvoye = String(ligne[COL_ENVOYE - 1]).trim().toLowerCase();

    // Ne traiter que les lignes éligibles et pas encore envoyées
    if (eligible !== "oui" || dejaEnvoye === "oui") {
      continue;
    }

    const lead = {
      date:             String(ligne[COL.DATE - 1]).trim(),
      prenom:           String(ligne[COL.PRENOM - 1]).trim(),
      nom:              String(ligne[COL.NOM - 1]).trim(),
      whatsapp:         normaliserTelephone(String(ligne[COL.WHATSAPP - 1]).trim()),
      email:            String(ligne[COL.EMAIL - 1]).trim(),
      code_postal:      String(ligne[COL.CODE_POSTAL - 1]).trim(),
      type_logement:    String(ligne[COL.TYPE_LOGEMENT - 1]).trim(),
      statut:           String(ligne[COL.STATUT - 1]).trim(),
      age_logement:     String(ligne[COL.AGE_LOGEMENT - 1]).trim(),
      chauffage_actuel: String(ligne[COL.CHAUFFAGE_ACTUEL - 1]).trim(),
      foyer:            String(ligne[COL.FOYER - 1]).trim(),
      revenus:          String(ligne[COL.REVENUS - 1]).trim(),
      score_lead:       String(ligne[COL.SCORE_LEAD - 1]).trim(),
      aide_estimee:     String(ligne[COL.AIDE_ESTIMEE - 1]).trim(),
      eligible:         String(ligne[COL.ELIGIBLE - 1]).trim(),
    };

    // Vérification minimale
    if (!lead.prenom || !lead.whatsapp) {
      Logger.log(`Ligne ${i + 1} ignorée — prénom ou WhatsApp manquant`);
      continue;
    }

    // Envoyer au serveur
    const succes = envoyerVersServeur(lead);

    if (succes) {
      // Marquer comme envoyé dans le sheet
      sheet.getRange(i + 1, COL_ENVOYE).setValue("Oui");
      Logger.log(`✓ Lead envoyé : ${lead.prenom} ${lead.nom} (${lead.whatsapp})`);
    } else {
      Logger.log(`✗ Échec envoi pour : ${lead.prenom} ${lead.nom}`);
    }

    // Pause pour éviter le rate limiting
    Utilities.sleep(500);
  }
}


function envoyerVersServeur(lead) {
  try {
    const options = {
      method: "post",
      contentType: "application/json",
      headers: {
        "X-Webhook-Secret": WEBHOOK_SECRET,
      },
      payload: JSON.stringify(lead),
      muteHttpExceptions: true,
    };

    const response = UrlFetchApp.fetch(SERVER_URL, options);
    const code = response.getResponseCode();

    if (code === 200) {
      return true;
    } else {
      Logger.log(`Erreur serveur ${code} : ${response.getContentText()}`);
      return false;
    }
  } catch (e) {
    Logger.log(`Exception : ${e.message}`);
    return false;
  }
}


function normaliserTelephone(tel) {
  // Supprimer espaces, tirets, points
  tel = tel.replace(/[\s\-\.]/g, "");

  // Convertir format français 06/07 → +336/+337
  if (tel.startsWith("06") || tel.startsWith("07")) {
    tel = "+33" + tel.substring(1);
  }

  // Ajouter + si manquant pour les numéros internationaux
  if (!tel.startsWith("+") && tel.length > 10) {
    tel = "+" + tel;
  }

  return tel;
}
