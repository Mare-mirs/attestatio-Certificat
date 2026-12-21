"""Test d'interface automatique (bureau, sous Xvfb) : parcourt tous les écrans et formulaires."""
import os
import sys

os.environ["KIVY_NO_ARGS"] = "1"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kivy.clock import Clock  # noqa: E402

import main  # noqa: E402
import modeles  # noqa: E402

RES = []


def etape(app, dt):
    try:
        app.aller("historique"); app.retour()
        app.aller("reglages"); app.sm.get_screen("reglages").enregistrer()
        for doc_id in modeles.DOCUMENTS:
            app.nouveau(doc_id)
            f = app.ec_form
            RES.append((doc_id, len(f.widgets), sum(1 for w in f.widgets.values() if w._visible)))
        # remplissage et génération réels
        app.nouveau("demande_absence")
        w = app.ec_form.widgets
        w["nom"].input.text = "Pierre GANGNIZO"
        w["fonction"].input.text = "Collaborateur du Régisseur"
        w["date_debut"].input.text = "01/10/2026"
        w["motif"].input.text = "raison de santé"
        app.ec_form.generer()
        RES.append(("resultat", app.sm.current, app.ec_res.meta["chemin_docx"] if app.ec_res.meta else None))
        # formulaire conditionnel : certificat admin (nature Commande masque n° marché)
        app.nouveau("certificat_administratif")
        w = app.ec_form.widgets
        w["nature"]._valeur = "Commande"; w["nature"].on_change()
        RES.append(("masque_numero_marche", not w["numero_marche"]._visible))
        app.ec_form.generer()  # doit signaler des erreurs (champs vides) sans planter
        RES.append(("erreurs_affichees", app.sm.current))
        app.modifier(app.ec_res.meta)
        RES.append(("modifier", app.sm.current))
    except Exception:
        import traceback; traceback.print_exc(); RES.append(("ERREUR",))
    finally:
        app.stop()


class T(main.AttestationsApp):
    def on_start(self):
        super().on_start()
        Clock.schedule_once(lambda dt: etape(self, dt), 1.0)


if __name__ == "__main__":
    T().run()
    for r in RES:
        print("RES", r)
