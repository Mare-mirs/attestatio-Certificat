# Attestations Djidja — génération d'attestations et de certificats (Android)

Application Kivy/KivyMD qui génère des documents Word (.docx) à l'en-tête officiel de la
Mairie de Djidja, d'après les bordereaux analysés (13 fichiers → 8 modèles + 2 lots).

## Structure
| Fichier | Rôle |
|---|---|
| `main.py` | Interface (accueil, formulaire, résultat, historique, réglages) |
| `modeles.py` | **Champs (variables) et textes officiels — à modifier en priorité** |
| `moteur.py` | Validation + mise en page Word + création du `.json` |
| `docx_writer.py` | Écriture du .docx (zipfile, sans python-docx/lxml → build Android fiable) |
| `stockage.py` | Réglages (signataires, coordonnées), métadonnées `.json` |
| `partage.py` | Export vers Téléchargements (MediaStore), partage, ouverture |
| `config.py` | Chemins, en-tête, mise en page, taux de TVA / retenue par régime |
| `outils.py` | Dates en français, montants, nombres en lettres, accords |
| `tests/` | `test_moteur.py` (génère un exemple de chaque document), `smoke_ui.py` (test d'interface) |

## Documents et variables
Variables communes : signataire, N° d'ordre (facultatif), suffixe de référence (facultatif), date d'édition, ampliations.

| Document | Variables propres |
|---|---|
| Attestation de travail | civilité, nom, situation (agent / élu / ancien), poste, catégorie-échelle-échelon, date de début, précision de date, date de fin (mandat ou période), postes occupés, paragraphe d'appréciation |
| Attestation de présence au poste | civilité, nom, naissance (date + lieu), poste, grade, agent depuis, présent depuis, précision, poste actuel |
| Attestation de validité de service | civilité, nom, naissance, poste, grade, acte de nomination, en service depuis, poste actuel, fin (contrat / retraite) + date |
| Travail + présence / Validité + présence | union des deux (fichier de 2 pages, 2 numéros d'ordre) |
| Non jouissance de congé | civilité, nom, poste, acte de nomination, année(s) |
| Certificat d'indigence | demande (n°, date), fiche (n°, date), enquête par, civilité, nom, profession, adresse, difficulté, finalité |
| Certificat administratif | prestataire, type de structure, marché/commande (n°, date), type de prestation, objet, localités, base TTC/HT, montant, régime REEL/TPS, TVA manuelle, montant en lettres |
| Lettre officielle / avis de non objection | destinataire, objet, formule d'appel, corps, politesse |
| Demande de permission d'absence | nom, fonction, téléphones, destinataire, objet, 1er/dernier jour, motif, appel, politesse |

### Calcul du certificat administratif
TVA 18 % ; HT = TTC / 1,18. TVA à prélever : **TPS = 100 %** de la TVA, **REEL = 40 %** (déduit des bordereaux :
2 439 720 = 40 % × 6 099 300). Si la règle change : `RETENUE_TVA` dans `config.py`, ou saisir « TVA à prélever » à la main.

## Construire l'APK
**GitHub Actions (recommandé)** : le workflow *Build APK* compile l'APK sur chaque push et chaque
pull request. Pour le lancer manuellement, ouvrez l'onglet *Actions* → *Build APK* →
*Run workflow*, puis téléchargez l'artefact `attestations-djidja-apk`.

**Local (Linux/WSL)** :
```bash
python3 -m pip install --user --upgrade buildozer "cython==0.29.37" virtualenv
buildozer -v android debug      # APK dans bin/
```

## Test sur PC
```bash
pip install kivy==2.3.0 kivymd==1.2.0 pygments
python main.py
python tests/test_moteur.py     # génère tests/sortie/*.docx
```

## Modifier / ajouter un document
Dans `modeles.py` : écrire `champs_xxx()` et `blocs_xxx(d, ctx)`, puis l'ajouter à `DOCUMENTS`.
Les signataires, téléphones, IFU et ville se changent dans l'écran **Réglages** de l'app.

## Limites
- Word uniquement (pas de PDF sur Android) ; format Letter comme les bordereaux (`config.PAGE`).
- Android 10+ : fichier copié dans *Téléchargements/AttestationsDjidja* ; partage via l'URI MediaStore.
- Le texte est corrigé par rapport aux bordereaux (accords « délivrée », « exercer », « Le Maire »).
