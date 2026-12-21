"""Attestations & Certificats — Mairie de Djidja (Kivy / KivyMD 1.2.0).

main.py ne contient que l'interface. Les textes et champs sont dans modeles.py,
la génération Word dans moteur.py / docx_writer.py.
"""
import logging
import os
import sys
import traceback

import config

logging.basicConfig(filename=config.fichier_log(), level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("app")


def _hook(t, v, tb):
    log.error("Exception non gérée:\n%s", "".join(traceback.format_exception(t, v, tb)))
    sys.__excepthook__(t, v, tb)


sys.excepthook = _hook

from datetime import date  # noqa: E402

from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.metrics import dp  # noqa: E402
from kivymd.app import MDApp  # noqa: E402
from kivymd.icon_definitions import md_icons  # noqa: E402
from kivymd.toast import toast  # noqa: E402
from kivymd.uix.boxlayout import MDBoxLayout  # noqa: E402
from kivymd.uix.button import MDFlatButton, MDIconButton, MDRaisedButton  # noqa: E402
from kivymd.uix.dialog import MDDialog  # noqa: E402
from kivymd.uix.label import MDLabel  # noqa: E402
from kivymd.uix.list import IconLeftWidget, MDList, TwoLineAvatarListItem, TwoLineListItem  # noqa: E402
from kivymd.uix.menu import MDDropdownMenu  # noqa: E402
from kivymd.uix.pickers import MDDatePicker  # noqa: E402
from kivymd.uix.screen import MDScreen  # noqa: E402
from kivymd.uix.screenmanager import MDScreenManager  # noqa: E402
from kivymd.uix.scrollview import MDScrollView  # noqa: E402
from kivymd.uix.textfield import MDTextField  # noqa: E402
from kivymd.uix.toolbar import MDTopAppBar  # noqa: E402

import modeles  # noqa: E402
import moteur  # noqa: E402
import outils  # noqa: E402
import partage  # noqa: E402
import stockage  # noqa: E402


def icone(nom, defaut="file-document-outline"):
    return nom if nom in md_icons else defaut


def auto_hauteur(box):
    box.size_hint_y = None
    box.bind(minimum_height=box.setter("height"))


# ====================================================================== champ de formulaire
class ChampWidget(MDBoxLayout):
    """Un champ du formulaire (texte, date, choix…), avec affichage conditionnel et erreur."""

    def __init__(self, champ, valeur, signataires, on_change, **kw):
        super().__init__(orientation="vertical", **kw)
        self.champ = champ
        self.on_change = on_change
        self._visible = True
        self._valeur = valeur or ""
        self._options = []
        self.input = None
        auto_hauteur(self)
        t = champ["type"]
        if t == "section":
            self.add_widget(MDLabel(text=champ["label"], bold=True, font_style="Subtitle1", theme_text_color="Primary",
                                    adaptive_height=True, padding=(0, dp(14), 0, dp(4))))
            return
        aide = champ.get("aide") or ""
        self.input = MDTextField(hint_text=champ["label"] + (" *" if champ["requis"] else ""), mode="rectangle",
                                 helper_text=aide, helper_text_mode="on_focus")
        self._aide = aide
        if t in ("texte", "nombre", "multiligne"):
            self.input.text = self._valeur
            if t == "multiligne":
                self.input.multiline = True
                self.input.max_height = dp(160)
            if t == "nombre":
                self.input.input_type = "number"
            self.input.bind(text=lambda *_: self.on_change())
            self.add_widget(self.input)
        elif t == "date":
            self.input.text = self._valeur
            self.input.hint_text = champ["label"] + (" *" if champ["requis"] else "") + " — JJ/MM/AAAA"
            self.input.bind(text=lambda *_: self.on_change())
            ligne = MDBoxLayout(spacing=dp(4))
            auto_hauteur(ligne)
            ligne.add_widget(self.input)
            ligne.add_widget(MDIconButton(icon="calendar", pos_hint={"center_y": 0.55}, on_release=self._ouvrir_date))
            self.add_widget(ligne)
        else:  # choix / signataire
            if t == "signataire":
                self._options = list(signataires)
            else:
                self._options = [(c, c) for c in champ["choix"]]
            self.input.readonly = True
            self.input.icon_right = icone("menu-down", "chevron-down")
            self._afficher_choix()
            self.input.bind(focus=self._focus_choix)
            self.add_widget(self.input)

    # ---- valeur
    def get(self):
        if self.champ["type"] in ("choix", "signataire"):
            return self._valeur
        return self.input.text if self.input else ""

    def montrer(self, oui):
        if oui == self._visible:
            return
        self._visible = oui
        if oui:
            self.opacity, self.disabled, self.height = 1, False, self.minimum_height
        else:
            self.opacity, self.disabled, self.height = 0, True, 0

    def set_erreur(self, msg):
        if not self.input:
            return
        if msg:
            self.input.error = True
            self.input.helper_text = msg
            self.input.helper_text_mode = "persistent"
        else:
            self.input.error = False
            self.input.helper_text = self._aide
            self.input.helper_text_mode = "on_focus"

    # ---- date
    def _ouvrir_date(self, *_):
        d = outils.parse_date(self.input.text) or date.today()
        sel = MDDatePicker(year=d.year, month=d.month, day=d.day)
        sel.bind(on_save=self._date_ok)
        sel.open()

    def _date_ok(self, _inst, valeur, _plage):
        self.input.text = valeur.strftime("%d/%m/%Y")

    # ---- choix
    def _afficher_choix(self):
        libelle = next((l for v, l in self._options if v == self._valeur), "")
        if not libelle and self._options and self.champ["type"] == "signataire":
            self._valeur, libelle = self._options[0]
        self.input.text = libelle

    def _focus_choix(self, inst, focus):
        if not focus:
            return
        Clock.schedule_once(lambda dt: setattr(inst, "focus", False), 0.05)
        items = [{"viewclass": "OneLineListItem", "text": lab, "on_release": (lambda v=val: self._choisir(v))}
                 for val, lab in self._options]
        self._menu = MDDropdownMenu(caller=self.input, items=items, width_mult=6, max_height=dp(320))
        self._menu.open()

    def _choisir(self, valeur):
        self._valeur = valeur
        self._afficher_choix()
        self._menu.dismiss()
        self.on_change()


# ====================================================================== écrans
class EcranAccueil(MDScreen):
    def __init__(self, app, **kw):
        super().__init__(name="accueil", **kw)
        self.app = app
        col = MDBoxLayout(orientation="vertical")
        col.add_widget(MDTopAppBar(title="Attestations & Certificats", elevation=2,
                                   right_action_items=[[icone("history"), lambda x: app.aller("historique")],
                                                       [icone("cog"), lambda x: app.aller("reglages")]]))
        sv = MDScrollView()
        liste = MDList()
        for cat in modeles.CATEGORIES:
            liste.add_widget(MDLabel(text=cat, bold=True, theme_text_color="Primary", adaptive_height=True,
                                     padding=(dp(16), dp(16), dp(16), dp(4))))
            for doc_id, d in modeles.DOCUMENTS.items():
                if d["categorie"] != cat:
                    continue
                it = TwoLineAvatarListItem(text=d["titre"], secondary_text=d["description"],
                                           on_release=lambda x, i=doc_id: app.nouveau(i))
                it.add_widget(IconLeftWidget(icon=icone(d["icone"])))
                liste.add_widget(it)
        sv.add_widget(liste)
        col.add_widget(sv)
        self.add_widget(col)


class EcranFormulaire(MDScreen):
    def __init__(self, app, **kw):
        super().__init__(name="formulaire", **kw)
        self.app = app
        self.doc_id = None
        self.widgets = {}
        col = MDBoxLayout(orientation="vertical")
        self.barre = MDTopAppBar(title="", elevation=2, left_action_items=[[icone("arrow-left"), lambda x: app.retour()]])
        col.add_widget(self.barre)
        self.scroll = MDScrollView(do_scroll_x=False)
        self.liste = MDBoxLayout(orientation="vertical", padding=(dp(16), dp(8), dp(16), dp(24)), spacing=dp(6))
        auto_hauteur(self.liste)
        self.scroll.add_widget(self.liste)
        col.add_widget(self.scroll)
        bas = MDBoxLayout(size_hint_y=None, height=dp(64), padding=dp(8))
        bas.add_widget(MDRaisedButton(text="Générer le document Word", size_hint_x=1, on_release=lambda x: self.generer()))
        col.add_widget(bas)
        self.add_widget(col)

    def charger(self, doc_id, valeurs=None):
        self.doc_id = doc_id
        doc = modeles.DOCUMENTS[doc_id]
        self.barre.title = doc["titre"]
        self.liste.clear_widgets()
        self.widgets = {}
        sigs = [(s["id"], f"{s['label']} — {s['nom']}") for s in self.app.reglages["signataires"] if s["nom"]]
        for c in doc["champs"]:
            if valeurs is not None and c["cle"] in valeurs:
                val = valeurs[c["cle"]]
            else:
                val = outils.aujourdhui() if c["defaut"] == "aujourd_hui" else c["defaut"]
            w = ChampWidget(c, val, sigs, self._changement)
            self.widgets[c["cle"]] = w
            self.liste.add_widget(w)
        self._changement()
        self.scroll.scroll_y = 1

    def valeurs(self):
        return {k: w.get() for k, w in self.widgets.items()}

    def _changement(self, *_):
        v = self.valeurs()
        for w in self.widgets.values():
            w.montrer(moteur.evaluer_si(w.champ, v))

    def generer(self):
        try:
            v = self.valeurs()
            err = moteur.valider(self.doc_id, v, self.app.reglages)
            for cle, w in self.widgets.items():
                w.set_erreur(err.get(cle))
            if err:
                cle = next((c["cle"] for c in modeles.DOCUMENTS[self.doc_id]["champs"] if c["cle"] in err), None)
                toast(err.get(cle) or "Vérifiez les champs.")
                if cle in self.widgets:
                    self.scroll.scroll_to(self.widgets[cle])
                return
            meta = moteur.generer(self.doc_id, v, self.app.reglages)
            ref, label = partage.exporter(meta["chemin_docx"])
            meta["export"], meta["export_label"] = ref, label
            stockage.sauver_meta(meta)
            self.app.afficher_resultat(meta)
        except Exception as e:
            self.app.erreur(e)


class EcranResultat(MDScreen):
    def __init__(self, app, **kw):
        super().__init__(name="resultat", **kw)
        self.app = app
        self.meta = None
        col = MDBoxLayout(orientation="vertical", padding=dp(24), spacing=dp(14))
        col.add_widget(MDLabel(text="", size_hint_y=None, height=dp(24)))
        col.add_widget(MDIconButton(icon=icone("check-circle", "check"), icon_size=dp(72), pos_hint={"center_x": .5},
                                    theme_icon_color="Custom", icon_color=(0, .6, .3, 1), disabled=True))
        self.titre = MDLabel(text="", halign="center", font_style="H6", adaptive_height=True)
        self.detail = MDLabel(text="", halign="center", theme_text_color="Secondary", adaptive_height=True)
        col.add_widget(self.titre)
        col.add_widget(self.detail)
        for txt, fn in (("Partager", self.partager), ("Ouvrir dans Word / WPS", self.ouvrir),
                        ("Modifier ce document", self.modifier), ("Nouveau document", lambda: app.aller("accueil"))):
            col.add_widget(MDRaisedButton(text=txt, size_hint_x=1, on_release=lambda x, f=fn: f()))
        col.add_widget(MDLabel(text=""))
        self.add_widget(col)

    def afficher(self, meta):
        self.meta = meta
        self.titre.text = "Document généré"
        lieu = meta.get("export_label") or "Dossier interne de l'application (utilisez « Partager »)"
        self.detail.text = f"{meta['titre']}\n{meta['sujet']}\n\n{lieu}"

    def _action(self, fn):
        try:
            ok, msg = fn(self.meta["chemin_docx"], self.meta.get("export", ""))
            if not ok:
                toast(msg or "Action impossible.")
            elif msg:  # URI recréée
                self.meta["export"] = msg
                stockage.sauver_meta(self.meta)
        except Exception as e:
            self.app.erreur(e)

    def partager(self):
        self._action(partage.partager)

    def ouvrir(self):
        self._action(partage.ouvrir)

    def modifier(self):
        self.app.modifier(self.meta)


class EcranHistorique(MDScreen):
    def __init__(self, app, **kw):
        super().__init__(name="historique", **kw)
        self.app = app
        col = MDBoxLayout(orientation="vertical")
        col.add_widget(MDTopAppBar(title="Documents générés", elevation=2,
                                   left_action_items=[[icone("arrow-left"), lambda x: app.retour()]]))
        sv = MDScrollView()
        self.liste = MDList()
        sv.add_widget(self.liste)
        col.add_widget(sv)
        self.add_widget(col)

    def on_pre_enter(self, *a):
        self.liste.clear_widgets()
        metas = stockage.lister_documents()
        if not metas:
            self.liste.add_widget(MDLabel(text="Aucun document pour le moment.", halign="center",
                                          theme_text_color="Secondary", adaptive_height=True, padding=(0, dp(40))))
        for m in metas:
            self.liste.add_widget(TwoLineListItem(text=m["titre"], secondary_text=f"{m['sujet']} • {m['cree'][:16]}",
                                                  on_release=lambda x, mm=m: self.actions(mm)))

    def actions(self, meta):
        self.dlg = MDDialog(title=meta["titre"], text=f"{meta['sujet']}\n{meta['cree'][:16]}", buttons=[
            MDFlatButton(text="Modifier", on_release=lambda x: (self.dlg.dismiss(), self.app.modifier(meta))),
            MDFlatButton(text="Partager", on_release=lambda x: (self.dlg.dismiss(), self._partager(meta))),
            MDFlatButton(text="Supprimer", on_release=lambda x: (self.dlg.dismiss(), self._supprimer(meta))),
            MDFlatButton(text="Fermer", on_release=lambda x: self.dlg.dismiss())])
        self.dlg.open()

    def _partager(self, meta):
        ok, msg = partage.partager(meta["chemin_docx"], meta.get("export", ""))
        if not ok:
            toast(msg)

    def _supprimer(self, meta):
        self.dlg = MDDialog(title="Supprimer ce document ?", text="Le fichier Word interne sera supprimé "
                            "(la copie dans Téléchargements est conservée).", buttons=[
            MDFlatButton(text="Annuler", on_release=lambda x: self.dlg.dismiss()),
            MDFlatButton(text="Supprimer", on_release=lambda x: (self.dlg.dismiss(), stockage.supprimer_document(meta),
                                                                 self.on_pre_enter()))])
        self.dlg.open()


class EcranReglages(MDScreen):
    def __init__(self, app, **kw):
        super().__init__(name="reglages", **kw)
        self.app = app
        self.widgets = {}
        col = MDBoxLayout(orientation="vertical")
        col.add_widget(MDTopAppBar(title="Réglages", elevation=2,
                                   left_action_items=[[icone("arrow-left"), lambda x: app.retour()]]))
        sv = MDScrollView(do_scroll_x=False)
        self.liste = MDBoxLayout(orientation="vertical", padding=(dp(16), dp(8), dp(16), dp(24)), spacing=dp(6))
        auto_hauteur(self.liste)
        sv.add_widget(self.liste)
        col.add_widget(sv)
        bas = MDBoxLayout(size_hint_y=None, height=dp(64), padding=dp(8))
        bas.add_widget(MDRaisedButton(text="Enregistrer", size_hint_x=1, on_release=lambda x: self.enregistrer()))
        col.add_widget(bas)
        self.add_widget(col)

    def on_pre_enter(self, *a):
        self.liste.clear_widgets()
        self.widgets = {}
        for c in stockage.champs_reglages(self.app.reglages):
            w = ChampWidget(c, c["defaut"], [], lambda *_: None)
            if c["cle"]:
                self.widgets[c["cle"]] = w
            self.liste.add_widget(w)

    def enregistrer(self):
        try:
            vals = {k: w.get() for k, w in self.widgets.items()}
            stockage.appliquer_champs_reglages(self.app.reglages, vals)
            stockage.sauver_reglages(self.app.reglages)
            toast("Réglages enregistrés")
            self.app.retour()
        except Exception as e:
            self.app.erreur(e)


# ====================================================================== application
class AttestationsApp(MDApp):
    def build(self):
        self.title = config.NOM_APP
        self.theme_cls.primary_palette = "Green"
        self.theme_cls.accent_palette = "Amber"
        if not config.sur_android():
            Window.size = (400, 760)
        self.reglages = stockage.charger_reglages()
        self.pile = []
        self.sm = MDScreenManager()
        self.ec_form = EcranFormulaire(self)
        self.ec_res = EcranResultat(self)
        for ec in (EcranAccueil(self), self.ec_form, self.ec_res, EcranHistorique(self), EcranReglages(self)):
            self.sm.add_widget(ec)
        Window.bind(on_keyboard=self._touche)
        return self.sm

    def on_start(self):
        try:
            Window.softinput_mode = "below_target"
            partage.demander_permissions()
        except Exception:
            log.exception("on_start")

    # ---- navigation
    def aller(self, nom):
        if self.sm.current != nom:
            self.pile.append(self.sm.current)
            self.sm.current = nom

    def retour(self):
        self.sm.current = self.pile.pop() if self.pile else "accueil"

    def _touche(self, _w, key, *a):
        if key == 27:  # bouton retour Android
            if self.sm.current != "accueil":
                self.retour()
                return True
        return False

    # ---- actions
    def nouveau(self, doc_id):
        self.reglages = stockage.charger_reglages()
        self.ec_form.charger(doc_id)
        self.aller("formulaire")

    def modifier(self, meta):
        self.reglages = stockage.charger_reglages()
        self.ec_form.charger(meta["doc_id"], meta["donnees"])
        self.pile = ["accueil"]
        self.sm.current = "formulaire"

    def afficher_resultat(self, meta):
        self.ec_res.afficher(meta)
        self.pile = ["accueil"]
        self.sm.current = "resultat"

    def erreur(self, exc):
        log.error("Erreur: %s", "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
        self._dlg = MDDialog(title="Une erreur est survenue", text=f"{exc}\n\nDétails : {config.fichier_log()}",
                             buttons=[MDFlatButton(text="OK", on_release=lambda x: self._dlg.dismiss())])
        self._dlg.open()


if __name__ == "__main__":
    AttestationsApp().run()
