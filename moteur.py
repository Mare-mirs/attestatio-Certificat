"""Moteur : validation des champs, mise en page Word, création du .docx et du .json."""
import datetime
import os

import config
import modeles
import stockage
from docx_writer import Docx, p, tc, tableau, saut_page
from outils import parse_date, parse_nombre, slug, propre

_cache_img = {}


def _img(nom):
    if nom not in _cache_img:
        with open(config.ressource(nom), "rb") as f:
            _cache_img[nom] = f.read()
    return _cache_img[nom]


# ------------------------------------------------------------------ visibilité / validation
def evaluer_si(champ, valeurs):
    si = champ.get("si")
    if not si:
        return True
    cle, autorises = si
    v = str(valeurs.get(cle) or "").strip()
    if autorises is None:
        return bool(v)
    return v in autorises


def valider(doc_id, donnees, reglages):
    """Retourne {cle: message}. Dictionnaire vide = tout est valide."""
    doc = modeles.DOCUMENTS[doc_id]
    erreurs = {}
    for c in doc["champs"]:
        if not evaluer_si(c, donnees):
            continue
        v = str(donnees.get(c["cle"]) or "").strip()
        if not v:
            if c["requis"]:
                erreurs[c["cle"]] = "Champ obligatoire."
            continue
        if c["type"] == "date" and parse_date(v) is None:
            erreurs[c["cle"]] = "Date invalide (format JJ/MM/AAAA)."
        elif c["type"] == "nombre" and parse_nombre(v) is None:
            erreurs[c["cle"]] = "Nombre invalide."
        elif c["type"] == "choix" and v not in c["choix"]:
            erreurs[c["cle"]] = "Choix invalide."
        elif c["type"] == "signataire":
            s = stockage.signataires_par_id(reglages).get(v)
            if not s or not s["nom"]:
                erreurs[c["cle"]] = "Signataire non renseigné (voir Réglages)."
    if not erreurs and doc.get("verifier"):
        erreurs.update(doc["verifier"](donnees))
    elif doc.get("verifier"):
        # contrôles métier aussi quand d'autres champs sont faux, sans écraser les erreurs existantes
        for k, m in doc["verifier"](donnees).items():
            erreurs.setdefault(k, m)
    return erreurs


# ------------------------------------------------------------------ mise en page
def _entete(docx, reglages):
    com, E = reglages["commune"], config.ENTETE
    pg = config.PAGE
    larg_texte = pg["largeur"] - pg["gauche"] - pg["droite"]
    cols = [1550, 3350, 3182, larg_texte - 1550 - 3350 - 3182]

    armoiries = docx.image(_img("armoiries.png"), "png", 2.35, 2.4, "armoiries")
    logo = docx.image(_img("logo_commune.jpg"), "jpg", 3.0, 2.17, "logo")

    barre = tableau([900, 900, 900], [[
        tc(900, "<w:p/>", fond="008751"), tc(900, "<w:p/>", fond="FCD116"), tc(900, "<w:p/>", fond="E8112D")]],
        align="center", hauteur_ligne=60)

    centre = (p(E["republique"], align="center", b=True, size=18, font="Arial", before=40, after=60)
              + "".join(p(l, align="center", b=True, size=14, font="Arial Narrow") for l in E["ministere"])
              + p(E["departement"], align="center", b=True, size=18, font="Arial", before=60, after=80)
              + barre
              + p(E["commune"], align="center", b=True, size=20, font="Arial", before=70))
    droite = (p(f"\u260e : {com['tel1']}", size=20, before=30)
              + p(com["tel2"], size=20, left=300)
              + p(f"**IFU** : **{com['ifu']}**", size=20)
              + p("**E-mail :**", size=20)
              + p(f"__{com['email']}__", size=20, color="0000FF"))
    from docx_writer import p_xml
    c1 = tc(cols[0], p_xml(armoiries, align="center"), valign="center")
    c4 = tc(cols[3], p_xml(logo, align="right"), valign="center")
    docx.ajouter(tableau(cols, [[c1, tc(cols[1], centre), tc(cols[2], droite), c4]]))
    docx.ajouter(p("", border_bottom=True, size=4, after=60))


def _taille_titre(t):
    n = len(t)
    return 40 if n <= 28 else (32 if n <= 40 else 26)


def _rendre(docx, blocs, reglages):
    pg = config.PAGE
    larg = pg["largeur"] - pg["gauche"] - pg["droite"]
    for b in blocs:
        t = b["t"]
        if t == "entete":
            _entete(docx, reglages)
        elif t == "ref":
            docx.ajouter(p(b["texte"], before=160, after=60, size=24))
        elif t == "titre":
            docx.ajouter(p(b["texte"], align="center", b=True, font="Arial Black", size=_taille_titre(b["texte"]),
                           before=320, after=320, keep_next=True))
        elif t == "p":
            retrait = b.get("retrait", True)
            docx.ajouter(p(b["texte"], align=b.get("align", "both"), first=720 if retrait else 0,
                           line=360, after=160))
        elif t == "puces":
            for it in b["items"]:
                docx.ajouter(p(it, num=1, align="both", line=320, after=60))
            docx.ajouter(p("", after=80))
        elif t == "date":
            docx.ajouter(p(b["texte"], i=True, left=4700, before=200, after=60, keep_next=True))
        elif t == "signature":
            for m in b["mentions"]:
                docx.ajouter(p(m, b=True, align="center", left=4700, keep_next=True))
            docx.ajouter(p(b["nom"], b=True, align="center", left=4700,
                           before=900 if b["mentions"] else 1000, after=200))
        elif t == "ampliations":
            if b.get("inline"):
                txt = ", ".join(l + (f" {n}" if n else "") for l, n in b["items"])
                docx.ajouter(p(f"Ampliation : {txt}", i=True, size=20, before=200))
            else:
                docx.ajouter(p(b.get("titre", "Ampliations :"), i=True, size=20, before=240, keep_next=True))
                for lab, n in b["items"]:
                    docx.ajouter(p(f"__{lab}__" + (f"\t__{n}__" if n else ""), size=20, num=1,
                                   tabs=[(3300, "right", "dot")] if n else None))
        elif t == "table_lettre":
            g = "".join(p(l, size=24, after=20) for l in b["gauche"])
            d = "".join(p(l, size=24, after=20) for l in b["droite"])
            w1 = 4300
            docx.ajouter(tableau([w1, larg - w1], [[tc(w1, g), tc(larg - w1, d)]]))
        elif t == "espace":
            docx.ajouter(p("", before=b.get("h", 200)))
        elif t == "saut_page":
            docx.ajouter(saut_page())


def construire(doc_id, donnees, reglages):
    doc = modeles.DOCUMENTS[doc_id]
    sigs = stockage.signataires_par_id(reglages)
    ctx = {"r": reglages, "sig": sigs.get(donnees.get("signataire"))}
    docx = Docx(config.PAGE)
    _rendre(docx, doc["blocs"](donnees, ctx), reglages)
    return docx


def _sujet(donnees):
    for k in ("nom", "beneficiaire", "objet"):
        v = propre(donnees.get(k))
        if v:
            return v.splitlines()[0][:60]
    return ""


def generer(doc_id, donnees, reglages, dossier=None):
    """Valide puis crée <dossier>/<nom>.docx et <nom>.json. Retourne les métadonnées."""
    erreurs = valider(doc_id, donnees, reglages)
    if erreurs:
        raise ValueError(erreurs)
    doc = modeles.DOCUMENTS[doc_id]
    dossier = dossier or config.dossier_documents()
    os.makedirs(dossier, exist_ok=True)
    horo = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    nom = f"{slug(doc['titre'], 30)}_{slug(_sujet(donnees), 30)}_{horo}.docx"
    chemin = os.path.join(dossier, nom)
    construire(doc_id, donnees, reglages).enregistrer(chemin)
    meta = {"version": 1, "doc_id": doc_id, "titre": doc["titre"], "sujet": _sujet(donnees),
            "cree": stockage.maintenant(), "chemin_docx": chemin, "donnees": donnees, "export": ""}
    stockage.sauver_meta(meta)
    return meta
