"""Tests : génère un exemple de chaque document dans tests/sortie/ (à ouvrir dans Word)."""
import os
import sys
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
import moteur  # noqa: E402
import modeles  # noqa: E402
import outils  # noqa: E402
import stockage  # noqa: E402

SORTIE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sortie")

EXEMPLES = {
    "attestation_travail": dict(signataire="maire", civilite="Monsieur", nom="DUPONT Jean", situation=modeles.SIT_ELU,
                                poste="Chef d'Arrondissement de Houto", date_debut="06/03/2026",
                                motif_debut="date d'installation des Chefs d'Arrondissements du Conseil Communal de Djidja",
                                date_fin="05/03/2033", appreciation=modeles.APP_ELU, date_edition="27/08/2026",
                                ampliations="PDZ : 01\nCSCGC : 01\nArchives : 01"),
    "attestation_presence": dict(signataire="se", civilite="Madame", nom="MARTIN Claire", date_naissance="05/02/1974",
                                 lieu_naissance="Abomey", poste="Secrétaire Adjointe des Services Administratifs (SAA)",
                                 grade="catégorie C échelle 3 échelons 11", date_embauche="12/08/2002",
                                 poste_actuel="Collaborateur du Directeur du Développement Local", date_edition="31/08/2026"),
    "attestation_validite": dict(signataire="se", civilite="Monsieur", nom="KOFFI Paul", date_naissance="14/10/1989",
                                 lieu_naissance="Aguégués", poste="Secrétaire Administratif d'Arrondissement (SAA) de Agouna",
                                 nomination="par la décision N°12E/02/SE/C-DJ/DAAF/SA du 12 février 2026",
                                 date_service="16/02/2026", type_fin=modeles.FIN_CONTRAT, date_fin="15/02/2031",
                                 date_edition="27/08/2026", ampliations="Maire : 01\nArchives : 01"),
    "pack_travail_presence": dict(signataire="se", civilite="Monsieur", nom="DUPONT Jean", situation=modeles.SIT_AGENT,
                                  grade="catégorie A échelle 3, échelon 6", date_debut="02/01/2014",
                                  motif_debut="date de sa première prise de service",
                                  postes_occupes="Membre du Secrétariat de la PRMP (mars 2021- août 2022)\nAssistant en passation des marchés (septembre 2022-octobre 2022)",
                                  appreciation=modeles.APP_AGENT, date_edition="08/09/2026"),
    "pack_validite_presence": dict(signataire="se", civilite="Monsieur", nom="KOFFI Paul", poste="Secrétaire Administratif",
                                   date_service="16/02/2026", type_fin=modeles.FIN_RETRAITE, date_fin="05/02/2034",
                                   date_edition="31/08/2026"),
    "attestation_conge": dict(signataire="maire", civilite="Monsieur", nom="DUPONT Jean", poste="Secrétaire Exécutif de la mairie",
                              acte="conformément à l'arrêté communal n°12E/005/C-DJ/SG/SA du 15 avril 2022",
                              annees="2023, 2024, 2025", date_edition="24/08/2026", ampliations=""),
    "certificat_indigence": dict(signataire="daaf", ref_suffixe="SE/C-DJ/DAAF/DDLP/SA", civilite="Monsieur", nom="EDESSOU Stéphane",
                                 demande_ref="171/MASM/DC/SGM/MDDASM-Z/GUPS-Djidja", demande_date="11/09/2026",
                                 fiche_num="432", fiche_date="28/08/2026", enquete="le Guichet Unique de la Promotion Sociale de Djidja",
                                 profession="Jeune bachelier", adresse="Oungbèga, Village Ahito, maison DJEDJI",
                                 difficulte="éprouve actuellement des difficultés financières pour poursuivre ses études universitaires",
                                 finalite="afin de bénéficier d'une bourse d'étude MasterCard fondation", date_edition="11/09/2026"),
    "certificat_administratif": dict(signataire="se", beneficiaire="VIVRE POUR LA GLOIRE DE DIEU", type_structure="l'Etablissement",
                                     nature="Marché", numero_marche="12E/30", date_marche="11/11/2026", type_prestation="Travaux",
                                     objet="aux travaux de réhabilitation de dix-huit (18) Forages équipés de Pompes à Motricité humaine (FPM)",
                                     localites="Kpétéki, Awamé, Sankpiti centre, Honfinmé", base="TTC", montant="39 984 300",
                                     regime="REEL", en_lettres="Oui", date_edition="11/12/2026", ampliations="TC"),
    "lettre_officielle": dict(signataire="se", destinataire="A Monsieur le Directeur Général de l'Agence Nationale\nTél : 229 21 36 20 21\n01 BP : 2028 COTONOU",
                              objet="Demande d'Avis de Non Objection pour la réalisation d'un Point d'Eau Autonome",
                              appel="Monsieur le Directeur Général,", corps="Dans le cadre de l'objet ci-dessus, une ONG a promis la réalisation d'un point d'eau.\nA cet effet, je sollicite votre avis.",
                              politesse="Veuillez recevoir, Monsieur le Directeur Général, l'expression de mes sentiments déférents.",
                              date_edition="22/04/2026", ampliations="PDZ : 01\nMaire : 01"),
    "demande_absence": dict(nom="Pierre GANGNIZO", fonction="Collaborateur du Régisseur de la Mairie de Djidja",
                            telephones="0197854317 / 0144020302", destinataire="Monsieur le Secrétaire Exécutif de la Mairie de Djidja",
                            objet="Demande de permission d'absence", date_debut="01/10/2026", date_fin="02/10/2026",
                            motif="raison de santé (soins à l'hôpital CHD Abomey)", appel="Monsieur le Secrétaire Exécutif,",
                            politesse="Dans l'espoir d'une suite favorable, veuillez agréer, Monsieur le Secrétaire Exécutif, l'expression de mes salutations distinguées.",
                            date_edition="29/09/2026"),
}


class TestMoteur(unittest.TestCase):
    def test_tva(self):
        d = dict(montant="39 984 300", base="TTC", regime="REEL")
        self.assertEqual(modeles.calcul_tva(d), (39984300, 33885000, 6099300, 2439720))
        d = dict(montant="743 400", base="TTC", regime="TPS")
        self.assertEqual(modeles.calcul_tva(d), (743400, 630000, 113400, 113400))
        d = dict(montant="630 000", base="HT", regime="TPS")
        self.assertEqual(modeles.calcul_tva(d)[0], 743400)

    def test_lettres(self):
        self.assertEqual(outils.nombre_en_lettres(18), "dix-huit")
        self.assertEqual(outils.nombre_en_lettres(80), "quatre-vingts")

    def test_validation(self):
        r = stockage.charger_reglages()
        err = moteur.valider("attestation_travail", {"signataire": "se", "situation": modeles.SIT_ANCIEN}, r)
        self.assertIn("nom", err)
        self.assertIn("date_fin", err)

    def test_tous_les_documents(self):
        os.makedirs(SORTIE, exist_ok=True)
        r = stockage.charger_reglages()
        for doc_id in modeles.DOCUMENTS:
            self.assertIn(doc_id, EXEMPLES, f"exemple manquant : {doc_id}")
            meta = moteur.generer(doc_id, EXEMPLES[doc_id], r, dossier=SORTIE)
            with zipfile.ZipFile(meta["chemin_docx"]) as z:
                self.assertIn("word/document.xml", z.namelist())
            self.assertTrue(os.path.exists(os.path.splitext(meta["chemin_docx"])[0] + ".json"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
