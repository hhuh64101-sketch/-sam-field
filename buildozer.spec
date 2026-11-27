[app]
title = SAM Field Toolkit
package.name = samfield
package.domain = com.samcompany
source.dir = .
source.include_exts = py,png,jpg,kv,json,ttf
source.exclude_dirs = __pycache__,.venv,bin,.github,.buildozer
version = 0.4.1
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0,requests,urllib3,chardet,idna,certifi,arabic-reshaper==3.0.0,python-bidi==0.4.2
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE
android.api = 33
android.minapi = 23
android.ndk = 25b
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = False
android.accept_sdk_license = True
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
