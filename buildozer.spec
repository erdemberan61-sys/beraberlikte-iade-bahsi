[app]
icon.filename = %(source.dir)s/icon.png
title = Beraberlikte Iade Bahsi
package.name = beraberlikteiade
package.domain = com.erdem.bahis
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
version = 1.0
requirements = python3,kivy==2.2.1,pyjnius
p4a.branch = release-2024.01.21
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE
android.api = 33
android.target_sdk_version = 33
android.ndk = 25b
android.build_tools_version = 34.0.0
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 0
