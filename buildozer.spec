[app]
title = Attestations Djidja
package.name = attestationsdjidja
package.domain = bj.mairie.djidja
source.dir = .
source.include_exts = py,png,jpg,jpeg,json,txt,md
source.include_patterns = assets/*
source.exclude_dirs = tests, bin, .github, .buildozer, __pycache__
version = 1.0.0

# Pas de python-docx / lxml : le .docx est généré par docx_writer.py (zipfile)
requirements = python3,kivy==2.3.0,kivymd==1.2.0,pillow,pygments,pyjnius,android
p4a.branch = v2024.01.21

orientation = portrait
fullscreen = 0
icon.filename = %(source.dir)s/icone.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #FFFFFF

# Android 10+ : export via MediaStore (aucune permission). Android 5-9 : stockage.
android.permissions = WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 34
android.minapi = 21
android.ndk = 25b
android.ndk_api = 21
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.debug_artifact = apk
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
