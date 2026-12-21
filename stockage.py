"""Stockage : réglages (signataires, coordonnées) et métadonnées .json des documents."""
import copy
import datetime
import json
import os

import config


# ------------------------------------------------------------------ réglages
def charger_reglages():
    base = copy.deepcopy(config.REGLAGES_DEFAUT)
    try:
        with open(config.fichier_reglages(), encoding="utf-8") as f:
            saved = json.load(f)
    except Exception:
        return base
    base["commune"].update({k: v for k, v in saved.get("commune", {}).items() if k in base["commune"]})
    par_id = {s["id"]: s for s in saved.get("signataires", []) if "id" in s}
    for s in base["signataires"]:
        s.update({k: v for k, v in par_id.get(s["id"], {}).items() if k in s})
    return base


def sauver_reglages(r):
    with open(config.fichier_reglages(), "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)


def signataires_par_id(r):
    return {s["id"]: s for s in r["signataires"]}


def champs_reglages(r):
    """Liste de champs (même format que modeles.champ) pour l'écran Réglages."""
    def ch(cle, label, val, type_="texte"):
        return {"cle": cle, "label": label, "type": type_, "requis": False, "aide": "", "defaut": val,
                "choix": [], "si": None}
    c = r["commune"]
    champs = [ch(None, "Coordonnées de la mairie (en-tête)", "", "section"),
              ch("c__tel1", "Téléphone 1", c["tel1"]), ch("c__tel2", "Téléphone 2", c["tel2"]),
              ch("c__ifu", "IFU", c["ifu"]), ch("c__email", "E-mail", c["email"]),
              ch("c__ville", "Ville (lieu de signature)", c["ville"]),
              ch("c__prefixe_ref", "Préfixe de référence", c["prefixe_ref"])]
    for s in r["signataires"]:
        champs += [ch(None, s["label"], "", "section"),
                   ch(f"{s['id']}__nom", "Nom", s["nom"]),
                   ch(f"{s['id']}__mentions", "Mentions au-dessus du nom (séparées par « / »)", " / ".join(s["mentions"])),
                   ch(f"{s['id']}__autorite", "Autorité dans le texte (« Le Maire de la commune de Djidja »)", s["autorite"]),
                   ch(f"{s['id']}__ref_suffixe", "Suffixe de référence", s["ref_suffixe"])]
    return champs


def appliquer_champs_reglages(r, valeurs):
    for k, v in valeurs.items():
        if k.startswith("c__"):
            r["commune"][k[3:]] = v.strip()
    for s in r["signataires"]:
        s["nom"] = valeurs.get(f"{s['id']}__nom", s["nom"]).strip()
        s["autorite"] = valeurs.get(f"{s['id']}__autorite", s["autorite"]).strip()
        s["ref_suffixe"] = valeurs.get(f"{s['id']}__ref_suffixe", s["ref_suffixe"]).strip()
        m = valeurs.get(f"{s['id']}__mentions", " / ".join(s["mentions"]))
        s["mentions"] = [x.strip() for x in m.split("/") if x.strip()]
    return r


# ------------------------------------------------------------------ documents
def _chemin_json(chemin_docx):
    return os.path.splitext(chemin_docx)[0] + ".json"


def sauver_meta(meta):
    chemin = _chemin_json(meta["chemin_docx"])
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    return chemin


def charger_meta(chemin_json):
    with open(chemin_json, encoding="utf-8") as f:
        meta = json.load(f)
    # le dossier peut changer (mise à jour de l'app) : on reconstruit à partir du nom de fichier
    meta["chemin_docx"] = os.path.join(config.dossier_documents(), os.path.basename(meta["chemin_docx"]))
    return meta


def lister_documents():
    dossier = config.dossier_documents()
    metas = []
    for nom in os.listdir(dossier):
        if nom.endswith(".json"):
            try:
                m = charger_meta(os.path.join(dossier, nom))
                if os.path.exists(m["chemin_docx"]):
                    metas.append(m)
            except Exception:
                continue
    metas.sort(key=lambda m: m.get("cree", ""), reverse=True)
    return metas


def supprimer_document(meta):
    for chemin in (meta["chemin_docx"], _chemin_json(meta["chemin_docx"])):
        try:
            os.remove(chemin)
        except OSError:
            pass


def maintenant():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
