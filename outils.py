"""Outils : dates françaises, montants, nombres en lettres, accords grammaticaux."""
import re
from datetime import date, datetime

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
_MOIS_IDX = {m: i + 1 for i, m in enumerate(MOIS)}
_MOIS_IDX.update({"fevrier": 2, "aout": 8, "decembre": 12})


# ------------------------------------------------------------------ dates
def parse_date(texte):
    """Accepte 27/08/2026, 27-08-2026, 27.08.2026, 2026-08-27, '27 août 2026', '1er mars 2026'."""
    if isinstance(texte, (date, datetime)):
        return texte if isinstance(texte, date) and not isinstance(texte, datetime) else texte.date()
    s = (texte or "").strip().lower()
    if not s:
        return None
    m = re.fullmatch(r"(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})", s)
    try:
        if m:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
        if m:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        m = re.fullmatch(r"(\d{1,2})(?:er)?\s+([a-zéèêûôîç]+)\s+(\d{4})", s)
        if m and m.group(2) in _MOIS_IDX:
            return date(int(m.group(3)), _MOIS_IDX[m.group(2)], int(m.group(1)))
    except ValueError:
        return None
    return None


def date_fr(d, premier_er=True):
    """27 août 2026 / 1er novembre 2024 / 06 mars 2026 (jour sur 2 chiffres, comme les bordereaux)."""
    if d is None:
        return ""
    if d.day == 1 and premier_er:
        jour = "1er"
    else:
        jour = f"{d.day:02d}"
    return f"{jour} {MOIS[d.month - 1]} {d.year}"


def date_saisie(d):
    return d.strftime("%d/%m/%Y") if d else ""


def aujourdhui():
    return date_saisie(date.today())


def _jour_semaine(d, avec_mois=False):
    base = f"{JOURS[d.weekday()]} {d.day:02d}"
    return f"{base} {MOIS[d.month - 1]} {d.year}" if avec_mois else base


def periode_fr(d1, d2=None):
    """Formule pour une demande d'absence."""
    if d2 is None or d2 == d1:
        return f"la journée du {_jour_semaine(d1, True)}"
    if d2 < d1:
        d1, d2 = d2, d1
    meme_mois = (d1.month, d1.year) == (d2.month, d2.year)
    if (d2 - d1).days == 1 and meme_mois:
        return f"les journées du {_jour_semaine(d1)} et {_jour_semaine(d2, True)}"
    if meme_mois:
        return f"la période du {_jour_semaine(d1)} au {_jour_semaine(d2, True)}"
    return f"la période du {_jour_semaine(d1, True)} au {_jour_semaine(d2, True)}"


# ------------------------------------------------------------------ nombres
def parse_nombre(texte):
    """'39 984 300' -> 39984300 ; renvoie None si invalide."""
    s = re.sub(r"[\s\u00a0\u202f.]", "", str(texte or "")).replace(",", ".")
    s = re.sub(r"(?i)f?cfa|francs?", "", s)
    if not s or not re.fullmatch(r"\d+(\.\d+)?", s):
        return None
    return int(round(float(s)))


def montant(n):
    """39984300 -> '39 984 300' (espaces insécables)."""
    return f"{int(n):,}".replace(",", "\u00a0")


_UNITES = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit",
           "neuf", "dix", "onze", "douze", "treize", "quatorze", "quinze", "seize"]
_DIZ = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}


def _moins_100(n, final=True):
    if n < 17:
        return _UNITES[n]
    if n < 20:
        return "dix-" + _UNITES[n - 10]
    if n < 70:
        d, u = divmod(n, 10)
        if u == 0:
            return _DIZ[d]
        if u == 1:
            return _DIZ[d] + " et un"
        return _DIZ[d] + "-" + _UNITES[u]
    if n < 80:
        r = n - 60
        if r == 11:
            return "soixante et onze"
        return "soixante-" + _moins_100(r, final)
    r = n - 80
    if r == 0:
        return "quatre-vingts" if final else "quatre-vingt"
    return "quatre-vingt-" + _moins_100(r, final)


def _moins_1000(n, final=True):
    c, r = divmod(n, 100)
    if c == 0:
        return _moins_100(r, final)
    base = "cent" if c == 1 else _UNITES[c] + " cent"
    if r == 0:
        return base + ("s" if c > 1 and final else "")
    return base + " " + _moins_100(r, final)


def nombre_en_lettres(n):
    n = int(n)
    if n == 0:
        return "zéro"
    parts = []
    milliards, n = divmod(n, 1_000_000_000)
    millions, n = divmod(n, 1_000_000)
    milliers, reste = divmod(n, 1000)
    if milliards:
        parts.append(_moins_1000(milliards, False) + (" milliards" if milliards > 1 else " milliard"))
    if millions:
        parts.append(_moins_1000(millions, False) + (" millions" if millions > 1 else " million"))
    if milliers:
        parts.append("mille" if milliers == 1 else _moins_1000(milliers, False) + " mille")
    if reste:
        parts.append(_moins_1000(reste, True))
    return " ".join(parts)


# ------------------------------------------------------------------ texte
def maj1(s):
    return s[:1].upper() + s[1:] if s else s


def liste_fr(items):
    items = [str(i) for i in items if str(i).strip()]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " et " + items[-1]


def propre(s):
    """Nettoie une valeur saisie (espaces, balises de mise en forme internes)."""
    s = re.sub(r"[ \t]+", " ", str(s or "")).strip()
    return s.replace("**", "").replace("__", "")


def genre(civilite):
    f = (civilite or "").strip().lower() in ("madame", "mademoiselle", "mme", "mlle")
    e = "e" if f else ""
    return {
        "f": f, "e": e,
        "interesse": "l'intéressée" if f else "l'intéressé",
        "Interesse": "L'intéressée" if f else "L'intéressé",
        "ne": "née" if f else "né",
        "nomme": "la nommée" if f else "le nommé",
        "present": "présente" if f else "présent",
        "nomm": "nommée" if f else "nommé",
    }


def slug(s, maxi=40):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")
    return s[:maxi] or "document"
