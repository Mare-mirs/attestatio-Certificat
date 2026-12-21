"""Configuration : plateforme, chemins, identité de la commune, paramètres fiscaux."""
import os
import sys

NOM_APP = "Attestations Djidja"
VERSION = "1.0.0"

RACINE = os.path.dirname(os.path.abspath(__file__))
DOSSIER_ASSETS = os.path.join(RACINE, "assets")


def sur_android():
    return "ANDROID_ARGUMENT" in os.environ or hasattr(sys, "getandroidapilevel")


def ressource(nom):
    """Chemin absolu d'une ressource du dossier assets/."""
    return os.path.join(DOSSIER_ASSETS, nom)


def dossier_donnees():
    """Dossier privé de l'application (JSON, Word générés, réglages, log)."""
    if sur_android():
        try:
            from android.storage import app_storage_path  # type: ignore
            base = app_storage_path()
        except Exception:
            base = os.environ.get("ANDROID_PRIVATE", RACINE)
    else:
        base = os.path.join(os.path.expanduser("~"), ".attestations_djidja")
    os.makedirs(base, exist_ok=True)
    return base


def dossier_documents():
    d = os.path.join(dossier_donnees(), "documents")
    os.makedirs(d, exist_ok=True)
    return d


def fichier_reglages():
    return os.path.join(dossier_donnees(), "reglages.json")


def fichier_log():
    return os.path.join(dossier_donnees(), "app.log")


# Dossier visible par l'utilisateur (Téléchargements/<SOUS_DOSSIER_EXPORT>)
SOUS_DOSSIER_EXPORT = "AttestationsDjidja"
MIME_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

# ---------------------------------------------------------------- Mise en page
# Identique aux bordereaux d'origine (format Letter, marges 2,5 / 1,8 cm)
PAGE = {"largeur": 12240, "hauteur": 15840,
        "haut": 1417, "droite": 1041, "bas": 1417, "gauche": 1417}

# ---------------------------------------------------------------- En-tête
ENTETE = {
    "republique": "REPUBLIQUE DU BENIN",
    "ministere": ["MINISTERE DE LA DECENTRALISATION", "ET DE LA GOUVERNANCE LOCALE"],
    "departement": "DEPARTEMENT DU ZOU",
    "commune": "COMMUNE DE DJIDJA",
}

# ---------------------------------------------------------------- Fiscalité
TVA_TAUX = 18  # %
# Part de la TVA effectivement prélevée selon le régime d'imposition.
# Déduit des bordereaux : TPS -> 100 % (113 400 sur 113 400),
# REEL -> 40 % (2 439 720 sur 6 099 300). À vérifier / ajuster si la règle change.
RETENUE_TVA = {"TPS": 100, "REEL": 40}

# ---------------------------------------------------------------- Réglages par défaut
REGLAGES_DEFAUT = {
    "commune": {
        "tel1": "01 96 77 21 51",
        "tel2": "01 94 21 25 27",
        "ifu": "6 2010 0006 8508",
        "email": "mairie.djidja@yahoo.fr",
        "ville": "Djidja",
        "prefixe_ref": "N°12 E",
    },
    "signataires": [
        {"id": "maire", "label": "Le Maire", "nom": "Martin C. KATAKENON",
         "autorite": "Le Maire de la commune de Djidja",
         "mentions": [], "ref_suffixe": "C-DJ/SE/DAAF/SA"},
        {"id": "se", "label": "Le Secrétaire Exécutif", "nom": "Blaise AKPOTROSSOU",
         "autorite": "Le Secrétaire Exécutif de la Mairie de Djidja",
         "mentions": [], "ref_suffixe": "SE/C-DJ/DAAF/SA"},
        {"id": "adjoint1", "label": "1er Adjoint (pour le Maire)", "nom": "Germain ASSOKOU",
         "autorite": "Le Maire de la commune de Djidja",
         "mentions": ["Pour le Maire et PO.", "Le 1er Adjoint au Maire"],
         "ref_suffixe": "C-DJ/SE/DAAF/SA"},
        {"id": "daaf", "label": "Le DAAF (pour le SE)", "nom": "Issiakou MOUSSA",
         "autorite": "Le Secrétaire Exécutif de la Mairie de Djidja",
         "mentions": ["Pour le Secrétaire Exécutif et PO", "Le DAAF"],
         "ref_suffixe": "SE/C-DJ/DAAF/SA"},
        {"id": "autre", "label": "Autre signataire", "nom": "",
         "autorite": "Le Secrétaire Exécutif de la Mairie de Djidja",
         "mentions": [], "ref_suffixe": "SE/C-DJ/DAAF/SA"},
    ],
}
