[app]
title = Cashier Pro
package.name = cashierpro
package.domain = org.abusufyan
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,html,css,js,db
version = 2.0
requirements = python3,kivy,flask,werkzeug,pyopenssl,cryptography,requests,pyjnius,android
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 21
android.archs = arm64-v8a
icon.filename = %(source.dir)s/icon.png
[buildozer]
log_level = 2
warn_on_root = 1
android.release_artifact = apk
android.ndk = 25b
android.manifest.application = android:usesCleartextTraffic="true"
