[app]
title = SAM Field Toolkit
package.name = samfield
package.domain = com.samcompany
source.dir = .
source.include_exts = py,png,jpg,kv,json,ttf
source.exclude_dirs = __pycache__,.venv,bin,.github,.buildozer
version = 0.4.1
requirements = python3,kivy==2.3.0,requests,urllib3,chardet,idna,certifi,arabic-reshaper==3.0.0,python-bidi==0.4.2
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE
android.api = 34
android.minapi = 23
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = False
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
