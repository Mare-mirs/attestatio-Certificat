"""Export vers Téléchargements, partage et ouverture du .docx (Android) + repli PC.

Android 10+ (API 29+) : le fichier est écrit via MediaStore.Downloads (aucune permission
requise) et partagé avec l'URI content:// retournée -> pas besoin de FileProvider.
Android 5-9 : copie dans Download/ (permission stockage) + partage par URI fichier.
"""
import logging
import os
import shutil
import subprocess
import sys

import config

log = logging.getLogger("partage")


def _jni():
    from jnius import autoclass  # type: ignore
    return autoclass


def _activity():
    return _jni()("org.kivy.android.PythonActivity").mActivity


def sdk_int():
    return _jni()("android.os.Build$VERSION").SDK_INT


def demander_permissions():
    """Android < 10 uniquement : autorisation d'écrire dans Téléchargements."""
    if not config.sur_android():
        return
    try:
        if sdk_int() < 29:
            from android.permissions import request_permissions, Permission  # type: ignore
            request_permissions([Permission.WRITE_EXTERNAL_STORAGE, Permission.READ_EXTERNAL_STORAGE])
    except Exception:
        log.exception("permissions")


# ------------------------------------------------------------------ export
def exporter(chemin):
    """Copie le .docx dans Téléchargements. Retourne (référence, libellé) ; ('', '') si échec."""
    nom = os.path.basename(chemin)
    sous = config.SOUS_DOSSIER_EXPORT
    try:
        if config.sur_android():
            if sdk_int() >= 29:
                return _export_mediastore(chemin, nom, sous), f"Téléchargements/{sous}/{nom}"
            ref = _export_legacy(chemin, nom, sous)
            return ref, f"Download/{sous}/{nom}"
        dest = os.path.join(os.path.expanduser("~"), "Documents", sous)
        os.makedirs(dest, exist_ok=True)
        cible = os.path.join(dest, nom)
        shutil.copy2(chemin, cible)
        return cible, cible
    except Exception:
        log.exception("export")
        return "", ""


def _export_mediastore(chemin, nom, sous):
    A = _jni()
    ContentValues = A("android.content.ContentValues")
    Columns = A("android.provider.MediaStore$MediaColumns")
    Downloads = A("android.provider.MediaStore$Downloads")
    Env = A("android.os.Environment")
    resolver = _activity().getContentResolver()
    valeurs = ContentValues()
    valeurs.put(Columns.DISPLAY_NAME, nom)
    valeurs.put(Columns.MIME_TYPE, config.MIME_DOCX)
    valeurs.put(Columns.RELATIVE_PATH, f"{Env.DIRECTORY_DOWNLOADS}/{sous}")
    uri = resolver.insert(Downloads.EXTERNAL_CONTENT_URI, valeurs)
    if uri is None:
        raise RuntimeError("MediaStore.insert a retourné null")
    flux = resolver.openOutputStream(uri)
    try:
        with open(chemin, "rb") as f:
            while True:
                bloc = f.read(65536)
                if not bloc:
                    break
                flux.write(bytearray(bloc), 0, len(bloc))
        flux.flush()
    finally:
        flux.close()
    return uri.toString()


def _export_legacy(chemin, nom, sous):
    Env = _jni()("android.os.Environment")
    base = Env.getExternalStoragePublicDirectory(Env.DIRECTORY_DOWNLOADS).getAbsolutePath()
    dest = os.path.join(base, sous)
    os.makedirs(dest, exist_ok=True)
    cible = os.path.join(dest, nom)
    shutil.copy2(chemin, cible)
    return cible


# ------------------------------------------------------------------ partage / ouverture
def _uri(chemin, ref):
    A = _jni()
    Uri = A("android.net.Uri")
    if ref and ref.startswith("content://"):
        return Uri.parse(ref)
    # URI fichier (Android < 10) : désactive la vérification FileUriExposed
    StrictMode = A("android.os.StrictMode")
    Builder = A("android.os.StrictMode$VmPolicy$Builder")
    StrictMode.setVmPolicy(Builder().build())
    File = A("java.io.File")
    return Uri.fromFile(File(ref if ref and os.path.exists(ref) else chemin))


def _lancer(action, chemin, ref):
    A = _jni()
    Intent = A("android.content.Intent")
    cast = __import__("jnius").cast
    String = A("java.lang.String")
    uri = _uri(chemin, ref)
    if action == "partager":
        intent = Intent(Intent.ACTION_SEND)
        intent.setType(config.MIME_DOCX)
        intent.putExtra(Intent.EXTRA_STREAM, cast("android.os.Parcelable", uri))
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        intent = Intent.createChooser(intent, cast("java.lang.CharSequence", String("Partager le document")))
    else:
        intent = Intent(Intent.ACTION_VIEW)
        intent.setDataAndType(uri, config.MIME_DOCX)
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK)
    _activity().startActivity(intent)


def _android(action, chemin, ref):
    try:
        _lancer(action, chemin, ref)
        return True, ""
    except Exception as e:
        log.exception(action)
        if "ActivityNotFound" in repr(e):
            return False, "Aucune application ne peut ouvrir un fichier Word. Installez Word ou WPS Office."
    # URI périmée (fichier supprimé de Téléchargements) : on ré-exporte une fois
    try:
        nouvelle, _ = exporter(chemin)
        _lancer(action, chemin, nouvelle)
        return True, nouvelle
    except Exception:
        log.exception(action + " (2e essai)")
        return False, "Impossible d'effectuer cette action sur Android."


def partager(chemin, ref=""):
    if config.sur_android():
        return _android("partager", chemin, ref)
    return _desktop(os.path.dirname(chemin))


def ouvrir(chemin, ref=""):
    if config.sur_android():
        return _android("ouvrir", chemin, ref)
    return _desktop(chemin)


def _desktop(cible):
    try:
        if sys.platform.startswith("win"):
            os.startfile(cible)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", cible])
        else:
            subprocess.Popen(["xdg-open", cible])
        return True, ""
    except Exception as e:
        return False, str(e)
