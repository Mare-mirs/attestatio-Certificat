"""Modèles de documents : champs (variables) et textes officiels.

C'est LE fichier à modifier pour changer un libellé, ajouter un champ ou créer un
nouveau type de document. Chaque document déclare :
  - "champs"  : la liste des variables saisies par l'utilisateur
  - "blocs"   : une fonction (donnees, ctx) -> liste de blocs de mise en page
  - "verifier": (facultatif) contrôles supplémentaires -> {cle_champ: message}

Types de champ : texte | multiligne | date | nombre | choix | signataire
Un champ peut dépendre d'un autre : si=("cle", [valeurs]) -> affiché seulement alors
(valeurs=None : affiché dès que l'autre champ est renseigné).
Dans les textes, **gras** et __italique__ sont interprétés.
"""
import config
from outils import (date_fr, parse_date, parse_nombre, montant, nombre_en_lettres,
                    genre, maj1, propre, periode_fr, liste_fr)

NBSP = "\u00a0"

# --------------------------------------------------------------------- constantes
CIVILITES = ["Monsieur", "Madame", "Mademoiselle"]
SIT_AGENT = "Agent de la mairie en poste"
SIT_ELU = "Élu / responsable en fonction"
SIT_ANCIEN = "Ancien agent / ancien responsable"
APP_AUCUNE = "Aucune"
APP_AGENT = "Agent : cahier des charges"
APP_ELU = "Élu : code de l'administration territoriale"
FIN_AUCUNE, FIN_CONTRAT, FIN_RETRAITE = "Aucune", "Fin de contrat", "Départ à la retraite"
AMPL_STD = "PDZ : 01\nCSCGC : 01\nArchives : 01"


def champ(cle, label, type="texte", requis=False, aide="", defaut="", choix=None, si=None):
    return {"cle": cle, "label": label, "type": type, "requis": requis, "aide": aide,
            "defaut": defaut, "choix": choix or [], "si": si}


# --------------------------------------------------------------------- champs communs
def c_entete(sig="se"):
    return [
        champ("signataire", "Signataire", "signataire", True, defaut=sig),
        champ("numero", "N° d'ordre (facultatif)", aide="Vide = espace à compléter à la main"),
        champ("ref_suffixe", "Suffixe de référence (facultatif)",
              aide="Ex : SE/C-DJ/DAAF/SRHAG/SA — vide = suffixe du signataire"),
    ]


def c_identite():
    return [
        champ("civilite", "Civilité", "choix", True, defaut="Monsieur", choix=CIVILITES),
        champ("nom", "Nom et prénoms", requis=True, aide="Ex : KOULOUKOUI ETCHE Cosme"),
    ]


def c_pied(ampl=AMPL_STD):
    return [
        champ("date_edition", "Date d'édition", "date", True, defaut="aujourd_hui"),
        champ("ampliations", "Ampliations (une par ligne : Libellé : nombre)", "multiligne",
              aide="Ex : PDZ : 01 — laisser vide pour aucune", defaut=ampl),
    ]


# --------------------------------------------------------------------- briques de texte
def _d(d, cle):
    return parse_date(d.get(cle))


def _sujet(d):
    return f"{d['civilite']} **{propre(d['nom'])}**"


def _naissance(d, g):
    dn = _d(d, "date_naissance")
    if dn and propre(d.get("lieu_naissance")):
        return f"{g['ne']} le {date_fr(dn)} à {propre(d['lieu_naissance'])}"
    return ""


def _virgules(*parts):
    return ", ".join(p for p in parts if p)


def _ref(d, ctx, cle_num="numero"):
    sig, com = ctx["sig"], ctx["r"]["commune"]
    num = propre(d.get(cle_num)) or NBSP * 8
    suffixe = propre(d.get("ref_suffixe")) or sig["ref_suffixe"]
    return {"t": "ref", "texte": f"{com['prefixe_ref']}/{num}/{suffixe}"}


def _autorite(ctx):
    return ctx["sig"]["autorite"]


def _fonction(sig):
    return sig["autorite"].split(" de la ")[0]


def _ampl(d):
    items = []
    for ligne in str(d.get("ampliations") or "").splitlines():
        ligne = ligne.strip()
        if not ligne:
            continue
        lab, _, n = ligne.partition(":")
        items.append((propre(lab), propre(n)))
    return items


def _fin_bloc(d, ctx, prefixe_date="Fait à ", avec_ampl=True):
    ville = ctx["r"]["commune"]["ville"]
    sig = ctx["sig"]
    blocs = [
        {"t": "date", "texte": f"{prefixe_date}{ville}, le {date_fr(_d(d, 'date_edition'))}"},
        {"t": "signature", "mentions": sig["mentions"], "nom": sig["nom"]},
    ]
    if avec_ampl and _ampl(d):
        blocs.append({"t": "ampliations", "items": _ampl(d)})
    return blocs


def _foi(nature="attestation"):
    if nature == "attestation":
        return "En foi de quoi la présente attestation lui est délivrée pour servir et valoir ce que de droit."
    return "En foi de quoi le présent certificat lui est délivré pour servir et valoir ce que de droit."


# ===================================================================== ATTESTATION DE TRAVAIL
def champs_travail():
    return (c_entete("se") + c_identite() + [
        champ("situation", "Situation de l'intéressé(e)", "choix", True, defaut=SIT_AGENT,
              choix=[SIT_AGENT, SIT_ELU, SIT_ANCIEN]),
        champ("poste", "Fonction / poste", aide="Ex : Chef d'Arrondissement d'Agouna"),
        champ("grade", "Catégorie, échelle, échelon", si=("situation", [SIT_AGENT]),
              aide="Ex : catégorie A échelle 3, échelon 6"),
        champ("date_debut", "Date de début des fonctions", "date", True),
        champ("motif_debut", "Précision sur cette date (facultatif)",
              aide="Ex : date de sa première prise de service / date d'installation du Conseil"),
        champ("date_fin", "Date de fin (mandat ou période)", "date",
              si=("situation", [SIT_ELU, SIT_ANCIEN]),
              aide="Élu : fin du mandat (vide = « jusqu'à ce jour »). Ancien : obligatoire"),
        champ("postes_occupes", "Postes occupés (un par ligne, avec la période)", "multiligne",
              si=("situation", [SIT_AGENT]),
              aide="Ex : Assistant en passation des marchés (septembre 2022-octobre 2022)"),
        champ("appreciation", "Paragraphe d'appréciation", "choix", False, defaut=APP_AUCUNE,
              choix=[APP_AUCUNE, APP_AGENT, APP_ELU]),
    ] + c_pied())


def blocs_travail(d, ctx, cle_num="numero"):
    g = genre(d["civilite"])
    sit = d["situation"]
    debut, fin = date_fr(_d(d, "date_debut")), date_fr(_d(d, "date_fin"))
    poste, motif = propre(d.get("poste")), propre(d.get("motif_debut"))
    if sit == SIT_AGENT:
        grade = propre(d.get("grade"))
        corps = _virgules(_sujet(d), poste) + ", est agent de la Mairie de Djidja"
        if grade:
            corps += f" de la {grade}"
        corps += f" et exerce ses fonctions depuis le {debut}"
        corps += f", {motif}." if motif else "."
    elif sit == SIT_ELU:
        corps = _virgules(_sujet(d), poste) + f", exerce effectivement ses fonctions depuis le {debut}"
        if fin:
            corps += (f", {motif}" if motif else "") + f". Son mandat prend fin le {fin}."
        else:
            corps += (f", {motif}" if motif else "") + ", jusqu'à ce jour."
    else:
        corps = _virgules(_sujet(d), poste) + f", a exercé ses fonctions du {debut} au {fin}."
    blocs = [{"t": "entete"}, _ref(d, ctx, cle_num), {"t": "titre", "texte": "ATTESTATION DE TRAVAIL"},
             {"t": "p", "texte": f"{_autorite(ctx)}, soussigné, atteste que {corps}"}]
    postes = [propre(x) for x in str(d.get("postes_occupes") or "").splitlines() if propre(x)]
    if sit == SIT_AGENT and postes:
        blocs += [{"t": "p", "texte": f"Pendant ses fonctions, {g['interesse']} a occupé plusieurs postes dont "
                                      f"{'celui' if len(postes) == 1 else 'ceux'} de :"},
                  {"t": "puces", "items": postes}]
    app = d.get("appreciation")
    if app == APP_AGENT:
        blocs.append({"t": "p", "texte": f"{g['Interesse']} a fait preuve d'efficacité et de rigueur dans la gestion "
                                         "de toutes les tâches conformément à ses cahiers de charges."})
    elif app == APP_ELU:
        blocs.append({"t": "p", "texte": f"Pendant ses fonctions, {g['interesse']} a fait preuve d'efficacité et de "
                                         "rigueur dans la gestion de toutes les tâches conformément à ses attributions "
                                         "prévues dans le code de l'administration territoriale en vigueur."})
    blocs.append({"t": "p", "texte": _foi()})
    return blocs + _fin_bloc(d, ctx)


def verif_travail(d):
    e = {}
    sit = d.get("situation")
    if sit in (SIT_ELU, SIT_ANCIEN) and not propre(d.get("poste")):
        e["poste"] = "Indiquez la fonction ou le poste."
    if sit == SIT_ANCIEN and not _d(d, "date_fin"):
        e["date_fin"] = "La date de fin est obligatoire pour un ancien agent / responsable."
    if _d(d, "date_debut") and _d(d, "date_fin") and _d(d, "date_fin") < _d(d, "date_debut"):
        e["date_fin"] = "La date de fin précède la date de début."
    return e


# ===================================================================== ATTESTATION DE PRESENCE AU POSTE
def champs_presence():
    return (c_entete("se") + c_identite() + [
        champ("date_naissance", "Date de naissance (facultatif)", "date"),
        champ("lieu_naissance", "Lieu de naissance (facultatif)"),
        champ("poste", "Fonction / poste", requis=True, aide="Ex : Deuxième Adjoint au Maire de la commune de Djidja"),
        champ("grade", "Catégorie, échelle, échelon (facultatif)", aide="Ex : catégorie C échelle 3 échelons 11"),
        champ("date_embauche", "Agent de la mairie depuis le (facultatif)", "date"),
        champ("date_debut", "Présent(e) à son poste depuis le (facultatif)", "date"),
        champ("motif_debut", "Précision sur cette date (facultatif)",
              aide="Ex : date d'installation du Conseil Communal de Djidja"),
        champ("poste_actuel", "Poste actuellement occupé (facultatif)",
              aide="Ex : Collaborateur du Directeur du Développement Local et de la Planification (DDLP)"),
    ] + c_pied())


def blocs_presence(d, ctx, cle_num="numero"):
    g = genre(d["civilite"])
    emb = _d(d, "date_embauche")
    debut = _d(d, "date_debut")
    motif = propre(d.get("motif_debut"))
    tete = _virgules(_sujet(d), _naissance(d, g), propre(d.get("poste")), propre(d.get("grade")),
                     f"agent de la Mairie de Djidja depuis le {date_fr(emb)}" if emb else "")
    if debut:
        verbe = f"est effectivement {g['present']} à son poste depuis le {date_fr(debut)}"
        verbe += (f", {motif}" if motif else "") + ", et continue d'exercer sa fonction jusqu'à ce jour."
    else:
        verbe = f"est effectivement {g['present']} à son poste de travail et exerce sa fonction jusqu'à ce jour."
    blocs = [{"t": "entete"}, _ref(d, ctx, cle_num), {"t": "titre", "texte": "ATTESTATION DE PRESENCE AU POSTE"},
             {"t": "p", "texte": f"{_autorite(ctx)} atteste que {tete}, {verbe}"}]
    if propre(d.get("poste_actuel")):
        blocs.append({"t": "p", "texte": f"{g['Interesse']} occupe actuellement le poste de {propre(d['poste_actuel'])}."})
    blocs.append({"t": "p", "texte": _foi()})
    return blocs + _fin_bloc(d, ctx)


def verif_naissance(d):
    if bool(_d(d, "date_naissance")) != bool(propre(d.get("lieu_naissance"))):
        return {"lieu_naissance": "Renseignez la date ET le lieu de naissance (ou aucun des deux)."}
    return {}


# ===================================================================== ATTESTATION DE VALIDITE DE SERVICE
def champs_validite():
    return (c_entete("se") + c_identite() + [
        champ("date_naissance", "Date de naissance (facultatif)", "date"),
        champ("lieu_naissance", "Lieu de naissance (facultatif)"),
        champ("poste", "Fonction / poste", requis=True,
              aide="Ex : Secrétaire Administratif d'Arrondissement (SAA) de Agouna"),
        champ("grade", "Catégorie, échelle, échelon (facultatif)"),
        champ("nomination", "Acte de nomination (facultatif)",
              aide="Ex : par la décision N°12E/02/SE/C-DJ/DAAF/SA du 12 février 2026 portant nomination…"),
        champ("date_service", "En service à la mairie depuis le", "date", True),
        champ("poste_actuel", "Poste actuellement occupé (facultatif)"),
        champ("type_fin", "Fin de service prévue", "choix", True, defaut=FIN_AUCUNE,
              choix=[FIN_AUCUNE, FIN_CONTRAT, FIN_RETRAITE]),
        champ("date_fin", "Date de fin de contrat / de départ à la retraite", "date",
              si=("type_fin", [FIN_CONTRAT, FIN_RETRAITE])),
    ] + c_pied())


def blocs_validite(d, ctx, cle_num="numero"):
    g = genre(d["civilite"])
    poste = propre(d.get("poste"))
    nomination = propre(d.get("nomination"))
    poste_txt = f"{g['nomm']} {poste} {nomination}" if nomination else poste
    tete = _virgules(_sujet(d), _naissance(d, g), poste_txt, propre(d.get("grade")))
    corps = f"{tete}, est effectivement en service à la mairie de Djidja depuis le {date_fr(_d(d, 'date_service'))}"
    if propre(d.get("poste_actuel")):
        corps += f" et occupe actuellement le poste de {propre(d['poste_actuel'])}"
    blocs = [{"t": "entete"}, _ref(d, ctx, cle_num), {"t": "titre", "texte": "ATTESTATION DE VALIDITE DE SERVICE"},
             {"t": "p", "texte": f"{_autorite(ctx)} atteste que {corps}."}]
    fin = _d(d, "date_fin")
    if d.get("type_fin") == FIN_CONTRAT and fin:
        blocs.append({"t": "p", "texte": f"{g['Interesse']} cessera d'exercer ses fonctions au terme de son contrat fixé au {date_fr(fin)}."})
    elif d.get("type_fin") == FIN_RETRAITE and fin:
        blocs.append({"t": "p", "texte": f"{g['Interesse']} fera valoir ses droits à la retraite à partir du {date_fr(fin)}."})
    blocs.append({"t": "p", "texte": _foi().replace("En foi de quoi la", "En foi de quoi, la")})
    return blocs + _fin_bloc(d, ctx)


def verif_validite(d):
    e = verif_naissance(d)
    if d.get("type_fin") in (FIN_CONTRAT, FIN_RETRAITE) and not _d(d, "date_fin"):
        e["date_fin"] = "Indiquez la date de fin."
    return e


# ===================================================================== NON JOUISSANCE DE CONGE
def champs_conge():
    return (c_entete("maire") + c_identite() + [
        champ("poste", "Fonction / poste", requis=True, aide="Ex : Secrétaire Exécutif de la mairie"),
        champ("acte", "Acte de nomination (facultatif)",
              aide="Ex : conformément à l'arrêté communal n°12E/005/C-DJ/SG/SA du 15 avril 2022 portant nomination…"),
        champ("annees", "Année(s) concernée(s)", requis=True, aide="Séparées par des virgules. Ex : 2023, 2024, 2025"),
    ] + c_pied(""))


def _annees(d):
    return [a for a in (x.strip() for x in str(d.get("annees") or "").replace(";", ",").replace(" et ", ",").split(","))
            if a]


def blocs_conge(d, ctx, cle_num="numero"):
    ans = _annees(d)
    acte = propre(d.get("acte"))
    sujet = _virgules(_sujet(d), propre(d.get("poste")))
    if acte:
        sujet += f" {acte}"
    periode = f"de l'année {ans[0]}" if len(ans) == 1 else f"des années {liste_fr(ans)}"
    return ([{"t": "entete"}, _ref(d, ctx, cle_num),
             {"t": "titre", "texte": "ATTESTATION DE NON JOUISSANCE DE CONGE ADMINISTRATIF"},
             {"t": "p", "texte": f"{_autorite(ctx)}, soussigné, atteste que {sujet}, n'a pas joui de ses congés "
                                 f"administratifs au titre {periode}."},
             {"t": "p", "texte": _foi()}] + _fin_bloc(d, ctx))


def verif_conge(d):
    ans = _annees(d)
    if not ans or any(not (a.isdigit() and len(a) == 4) for a in ans):
        return {"annees": "Saisissez des années à 4 chiffres, séparées par des virgules."}
    return {}


# ===================================================================== CERTIFICAT D'INDIGENCE
def champs_indigence():
    entete = c_entete("daaf")
    entete[2]["defaut"] = "SE/C-DJ/DAAF/DDLP/SA"
    return (entete + [
        champ("demande_ref", "N° de la demande de certificat (facultatif)",
              aide="Ex : 171/MASM/DC/SGM/MDDASM-Z/GUPS-Djidja"),
        champ("demande_date", "Date de la demande", "date", si=("demande_ref", None)),
        champ("fiche_num", "N° de la fiche de renseignement des cas (facultatif)", aide="Ex : 432"),
        champ("fiche_date", "Date de la fiche", "date", si=("fiche_num", None)),
        champ("enquete", "Enquête menée par (facultatif)", defaut="le Guichet Unique de la Promotion Sociale de Djidja"),
    ] + c_identite() + [
        champ("profession", "Qualité / profession (facultatif)", aide="Ex : Jeune bachelier"),
        champ("adresse", "Demeurant à", requis=True, aide="Ex : Oungbèga, Village Ahito, maison DJEDJI"),
        champ("difficulte", "Difficulté constatée (facultatif)",
              aide="Ex : éprouve actuellement des difficultés financières pour poursuivre ses études universitaires"),
        champ("finalite", "Finalité du certificat (facultatif)",
              aide="Ex : afin de bénéficier d'une bourse d'étude MasterCard fondation"),
        champ("date_edition", "Date d'édition", "date", True, defaut="aujourd_hui"),
    ])


def blocs_indigence(d, ctx, cle_num="numero"):
    g = genre(d["civilite"])
    blocs = [{"t": "entete"}, _ref(d, ctx, cle_num), {"t": "titre", "texte": "CERTIFICAT D'INDIGENCE"}]
    vus = []
    if propre(d.get("demande_ref")):
        dt = _d(d, "demande_date")
        vus.append(f"__**Vu** la demande de certificat d'indigence N°{propre(d['demande_ref'])}"
                   + (f" du {date_fr(dt)}" if dt else "") + " ;__")
    if propre(d.get("fiche_num")):
        dt = _d(d, "fiche_date")
        vus.append(f"__**vu** la fiche de renseignement des cas du dossier N°{propre(d['fiche_num'])}"
                   + (f" du {date_fr(dt)}" if dt else "") + ".__")
    if vus:
        blocs.append({"t": "puces", "items": vus})
    enq = f" après enquête menée par {propre(d['enquete'])}," if propre(d.get("enquete")) else ""
    ident = _virgules(f"{g['nomme']} **{propre(d['nom'])}**", propre(d.get("profession")))
    blocs.append({"t": "p", "texte": f"{_autorite(ctx)}, soussigné,{enq} certifie que {ident} demeurant à "
                                     f"{propre(d['adresse'])}, commune de Djidja, est en état d'indigence vivant dans "
                                     "les conditions de vie précaire."})
    if propre(d.get("difficulte")):
        blocs.append({"t": "p", "texte": f"{g['Interesse']} {propre(d['difficulte'])}."})
    fin = f" {propre(d['finalite'])}" if propre(d.get("finalite")) else " pour servir et valoir ce que de droit"
    blocs.append({"t": "p", "texte": f"En foi de quoi le présent certificat lui est délivré{fin}."})
    return blocs + _fin_bloc(d, ctx, prefixe_date="", avec_ampl=False)


# ===================================================================== CERTIFICAT ADMINISTRATIF
TYPES_STRUCTURE = ["l'Etablissement", "la Société", "l'Entreprise", "le Groupement"]
TYPES_PRESTATION = {"Travaux": ("lesdits travaux", "exécuté"), "Prestation": ("ladite prestation", "effectué"),
                    "Fournitures": ("lesdites fournitures", "livré"), "Services": ("lesdits services", "rendu")}


def champs_admin():
    return (c_entete("se") + [
        champ("beneficiaire", "Nom du prestataire", requis=True, aide="Ex : VIVRE POUR LA GLOIRE DE DIEU"),
        champ("type_structure", "Type de structure", "choix", True, defaut=TYPES_STRUCTURE[0], choix=TYPES_STRUCTURE),
        champ("nature", "Nature du contrat", "choix", True, defaut="Marché", choix=["Marché", "Commande"]),
        champ("numero_marche", "N° du marché", si=("nature", ["Marché"]), aide="Ex : 12E/30"),
        champ("date_marche", "Date du marché", "date", si=("nature", ["Marché"])),
        champ("type_prestation", "Type de prestation", "choix", True, defaut="Travaux", choix=list(TYPES_PRESTATION)),
        champ("objet", "Objet (avec l'article)", "multiligne", True,
              aide="Ex : aux travaux de réhabilitation de dix-huit (18) forages… / à la Prestation en Communication"),
        champ("localites", "Localités concernées (facultatif)", "multiligne"),
        champ("base", "Le montant saisi est", "choix", True, defaut="TTC", choix=["TTC", "HT"]),
        champ("montant", "Montant (F CFA)", "nombre", True, aide="Ex : 39 984 300"),
        champ("regime", "Régime d'imposition", "choix", True, defaut="REEL", choix=["REEL", "TPS"]),
        champ("tva_manuelle", "TVA à prélever si différente du calcul (facultatif)", "nombre",
              aide="Laisser vide pour le calcul automatique"),
        champ("en_lettres", "Montant TTC en lettres", "choix", False, defaut="Non", choix=["Non", "Oui"]),
    ] + c_pied("TC"))


def calcul_tva(d):
    """Retourne (ttc, ht, tva_totale, tva_a_prelever) à partir de la saisie."""
    taux = config.TVA_TAUX
    m = parse_nombre(d.get("montant")) or 0
    if d.get("base") == "HT":
        ht = m
        tva = int(round(ht * taux / 100))
        ttc = ht + tva
    else:
        ttc = m
        ht = int(round(ttc * 100 / (100 + taux)))
        tva = ttc - ht
    manuel = parse_nombre(d.get("tva_manuelle"))
    pct = config.RETENUE_TVA.get(d.get("regime"), 100)
    prelev = manuel if manuel is not None else int(round(tva * pct / 100))
    return ttc, ht, tva, prelev


def blocs_admin(d, ctx, cle_num="numero"):
    ttc, ht, tva, prelev = calcul_tva(d)
    marche = d.get("nature") == "Marché"
    mot_objet = "relatif" if marche else "relative"
    cont = f"du marché N°{propre(d.get('numero_marche'))} du {date_fr(_d(d, 'date_marche'))}" if marche else "de la commande"
    ce, verbe = TYPES_PRESTATION[d["type_prestation"]]
    struct = d["type_structure"]
    nom = propre(d["beneficiaire"])
    loc = f" ({propre(d['localites'])})" if propre(d.get("localites")) else ""
    mot = "marché" if marche else "commande"
    F = lambda n: f"**{montant(n)}{NBSP}F CFA**"
    ttc_txt = F(ttc) + (f" (__{nombre_en_lettres(ttc)} francs CFA__)" if d.get("en_lettres") == "Oui" else "")
    blocs = [{"t": "entete"}, _ref(d, ctx, cle_num), {"t": "titre", "texte": "CERTIFICAT ADMINISTRATIF"},
             {"t": "p", "texte": f"{_autorite(ctx)}, soussigné, Ordonnateur des crédits de la Commune de Djidja, atteste que "
                                 f"{struct} **{nom}** est titulaire {cont} {mot_objet} **{propre(d['objet'])}**{loc} "
                                 f"et a {verbe} {ce} pour un montant de :"},
             {"t": "puces", "items": [f"Montant TTC du {mot} : {ttc_txt}",
                                      f"Montant HT du {mot} : {F(ht)}",
                                      f"Montant de la TVA à prélever au taux de {config.TVA_TAUX}% : {F(tva)}"]},
             {"t": "p", "texte": f"{maj1(struct)} {nom} étant soumis au régime {d['regime']}, la TVA à prélever est : {F(prelev)}"},
             {"t": "p", "texte": "En foi de quoi, le présent certificat établi pour être pris en charge, est délivré "
                                 "pour servir et valoir ce que de droit."}]
    return blocs + _fin_bloc(d, ctx, prefixe_date="", avec_ampl=False) + (
        [{"t": "ampliations", "items": _ampl(d), "inline": True}] if _ampl(d) else [])


def verif_admin(d):
    e = {}
    if d.get("nature") == "Marché":
        if not propre(d.get("numero_marche")):
            e["numero_marche"] = "Indiquez le numéro du marché."
        if not _d(d, "date_marche"):
            e["date_marche"] = "Indiquez la date du marché."
    if parse_nombre(d.get("montant")) in (None, 0):
        e["montant"] = "Montant invalide."
    return e


# ===================================================================== LETTRE OFFICIELLE / AVIS DE NON OBJECTION
def champs_lettre():
    return (c_entete("se") + [
        champ("destinataire", "Destinataire (une ligne par information)", "multiligne", True,
              aide="A Monsieur le Directeur Général de … / Tél / E-mail / BP et ville"),
        champ("objet", "Objet", "multiligne", True,
              aide="Ex : Demande d'Avis de Non Objection pour la réalisation d'un Point d'Eau Autonome…"),
        champ("appel", "Formule d'appel", requis=True, defaut="Monsieur le Directeur Général,"),
        champ("corps", "Corps de la lettre (un paragraphe par ligne)", "multiligne", True),
        champ("politesse", "Formule de politesse", "multiligne", True,
              defaut="Veuillez recevoir, Monsieur le Directeur Général, l'expression de mes sentiments déférents."),
    ] + c_pied("PDZ : 01\nMaire : 01"))


def blocs_lettre(d, ctx, cle_num="numero"):
    ville = ctx["r"]["commune"]["ville"]
    sig = ctx["sig"]
    dest = [propre(x) for x in str(d["destinataire"]).splitlines() if propre(x)]
    blocs = [{"t": "entete"},
             {"t": "table_lettre", "gauche": [_ref(d, ctx, cle_num)["texte"]],
              "droite": [f"{ville}, le {date_fr(_d(d, 'date_edition'))}", _fonction(sig)] + dest},
             {"t": "espace", "h": 200},
             {"t": "p", "texte": f"**Objet** : {propre(d['objet'])}", "retrait": False, "align": "left"},
             {"t": "p", "texte": propre(d["appel"]), "retrait": False, "align": "left"}]
    for ligne in str(d["corps"]).splitlines():
        if propre(ligne):
            blocs.append({"t": "p", "texte": propre(ligne)})
    blocs.append({"t": "p", "texte": propre(d["politesse"])})
    blocs.append({"t": "signature", "mentions": sig["mentions"], "nom": sig["nom"]})
    if _ampl(d):
        blocs.append({"t": "ampliations", "items": _ampl(d), "titre": "**Ampliations**"})
    return blocs


# ===================================================================== DEMANDE D'ABSENCE
def champs_absence():
    return [
        champ("nom", "Votre nom et prénoms", requis=True, aide="Ex : Pierre GANGNIZO"),
        champ("fonction", "Votre fonction", requis=True, aide="Ex : Collaborateur du Régisseur de la Mairie de Djidja"),
        champ("telephones", "Téléphone(s) (facultatif)", aide="Ex : 0197854317 / 0144020302"),
        champ("destinataire", "Destinataire", requis=True, defaut="Monsieur le Secrétaire Exécutif de la Mairie de Djidja"),
        champ("objet", "Objet", requis=True, defaut="Demande de permission d'absence"),
        champ("date_debut", "Premier jour d'absence", "date", True),
        champ("date_fin", "Dernier jour (vide = un seul jour)", "date"),
        champ("motif", "Motif", "multiligne", True, aide="Ex : raison de santé (soins à l'hôpital CHD Abomey)"),
        champ("appel", "Formule d'appel", requis=True, defaut="Monsieur le Secrétaire Exécutif,"),
        champ("politesse", "Formule de politesse", "multiligne", True,
              defaut="Dans l'espoir d'une suite favorable, veuillez agréer, Monsieur le Secrétaire Exécutif, "
                     "l'expression de mes salutations distinguées."),
        champ("date_edition", "Date de la lettre", "date", True, defaut="aujourd_hui"),
    ]


def blocs_absence(d, ctx, cle_num="numero"):
    ville = ctx["r"]["commune"]["ville"]
    gauche = [f"**{propre(d['nom'])}**", propre(d["fonction"])]
    if propre(d.get("telephones")):
        gauche.append(propre(d["telephones"]))
    periode = periode_fr(_d(d, "date_debut"), _d(d, "date_fin"))
    return [{"t": "table_lettre", "gauche": gauche,
             "droite": [f"{ville} le {date_fr(_d(d, 'date_edition'))}", f"A {propre(d['destinataire'])}"]},
            {"t": "espace", "h": 300},
            {"t": "p", "texte": f"**Objet** : {propre(d['objet'])}", "retrait": False, "align": "left"},
            {"t": "p", "texte": propre(d["appel"]), "retrait": False, "align": "left"},
            {"t": "p", "texte": f"Par la présente, je me permets de solliciter une autorisation d'absence pour {periode}."},
            {"t": "p", "texte": f"Cette demande est motivée par {propre(d['motif'])}."},
            {"t": "p", "texte": propre(d["politesse"])},
            {"t": "signature", "mentions": [], "nom": propre(d["nom"])}]


def verif_absence(d):
    a, b = _d(d, "date_debut"), _d(d, "date_fin")
    if a and b and b < a:
        return {"date_fin": "Le dernier jour précède le premier."}
    return {}


# ===================================================================== CATALOGUE
def _fusion(champs_a, champs_b, apres=None):
    """Union de deux listes de champs (le premier gagne). apres={'numero': [champ,...]}."""
    cles = {c["cle"] for c in champs_a}
    res = list(champs_a) + [c for c in champs_b if c["cle"] not in cles]
    if apres:
        for cle, extra in apres.items():
            i = next(k for k, c in enumerate(res) if c["cle"] == cle)
            res[i + 1:i + 1] = extra
    return res


_NUM2 = champ("numero_2", "N° d'ordre de la 2e attestation (facultatif)")


def _pack(b1, b2):
    def blocs(d, ctx):
        return b1(d, ctx, "numero") + [{"t": "saut_page"}] + b2(d, ctx, "numero_2")
    return blocs


def _verif_pack_travail(d):
    e = verif_travail(d)
    e.update(verif_naissance(d))
    if d.get("situation") == SIT_ANCIEN:
        e["situation"] = "Une attestation de présence n'a pas de sens pour un ancien agent : utilisez l'attestation de travail seule."
    return e


DOCUMENTS = {
    "attestation_travail": {
        "titre": "Attestation de travail", "categorie": "Attestations du personnel", "icone": "briefcase-check-outline",
        "description": "Agent, élu ou ancien agent : fonctions, dates, postes occupés",
        "champs": champs_travail(), "blocs": blocs_travail, "verifier": verif_travail},
    "attestation_presence": {
        "titre": "Attestation de présence au poste", "categorie": "Attestations du personnel", "icone": "account-check-outline",
        "description": "Atteste qu'une personne est effectivement à son poste",
        "champs": champs_presence(), "blocs": blocs_presence, "verifier": verif_naissance},
    "attestation_validite": {
        "titre": "Attestation de validité de service", "categorie": "Attestations du personnel", "icone": "calendar-check",
        "description": "En service depuis…, fin de contrat ou départ à la retraite",
        "champs": champs_validite(), "blocs": blocs_validite, "verifier": verif_validite},
    "pack_travail_presence": {
        "titre": "Attestation de travail + présence au poste", "categorie": "Attestations du personnel",
        "icone": "file-multiple-outline", "description": "Les deux attestations en un seul fichier (2 pages)",
        "champs": _fusion(champs_travail(), champs_presence(), {"numero": [_NUM2]}),
        "blocs": _pack(blocs_travail, blocs_presence), "verifier": _verif_pack_travail},
    "pack_validite_presence": {
        "titre": "Validité de service + présence au poste", "categorie": "Attestations du personnel",
        "icone": "file-multiple-outline", "description": "Les deux attestations en un seul fichier (2 pages)",
        "champs": _fusion(champs_validite(), champs_presence(), {"numero": [_NUM2]}),
        "blocs": _pack(blocs_validite, blocs_presence), "verifier": lambda d: {**verif_validite(d), **verif_naissance(d)}},
    "attestation_conge": {
        "titre": "Attestation de non jouissance de congé", "categorie": "Attestations du personnel",
        "icone": "calendar-remove-outline", "description": "Congés administratifs non pris au titre de une ou plusieurs années",
        "champs": champs_conge(), "blocs": blocs_conge, "verifier": verif_conge},
    "certificat_indigence": {
        "titre": "Certificat d'indigence", "categorie": "Certificats", "icone": "hand-heart-outline",
        "description": "Référence de la demande, fiche d'enquête, bénéficiaire, finalité",
        "champs": champs_indigence(), "blocs": blocs_indigence, "verifier": None},
    "certificat_administratif": {
        "titre": "Certificat administratif (marché / commande)", "categorie": "Certificats", "icone": "cash-multiple",
        "description": "Montants TTC / HT / TVA calculés automatiquement, régime REEL ou TPS",
        "champs": champs_admin(), "blocs": blocs_admin, "verifier": verif_admin},
    "lettre_officielle": {
        "titre": "Lettre officielle / Avis de non objection", "categorie": "Courriers", "icone": "email-outline",
        "description": "Lettre à en-tête : destinataire, objet, corps, ampliations",
        "champs": champs_lettre(), "blocs": blocs_lettre, "verifier": None},
    "demande_absence": {
        "titre": "Demande de permission d'absence", "categorie": "Courriers", "icone": "calendar-account-outline",
        "description": "Lettre d'un agent à son chef (sans en-tête officiel)",
        "champs": champs_absence(), "blocs": blocs_absence, "verifier": verif_absence},
}

CATEGORIES = ["Attestations du personnel", "Certificats", "Courriers"]


def champs_de(doc_id):
    return DOCUMENTS[doc_id]["champs"]
