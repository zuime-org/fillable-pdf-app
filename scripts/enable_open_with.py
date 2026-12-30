#!/usr/bin/env python3
"""Enable "Open with..." PDF handling for the generated Capacitor native projects.

Run AFTER `npx cap add <platform>` / `npx cap sync <platform>`:
    python3 scripts/enable_open_with.py ios
    python3 scripts/enable_open_with.py android

iOS:
  - Replace ios/App/App/App.swift with native/ios/App.swift (SwiftUI .onOpenURL
    handler that reads the shared PDF and injects it into the WebView).
  - Register com.adobe.pdf in Info.plist CFBundleDocumentTypes so the app
    appears in the iOS share sheet / "Open with..." list.

Android:
  - Replace MainActivity.java with native/android/MainActivity.java (reads the
    VIEW/SEND content:// or file:// URI and injects the PDF into the WebView).
  - Add VIEW + SEND application/pdf intent-filters to MainActivity so the app
    appears in the Android share sheet.
"""
import plistlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def do_ios():
    swift_src = ROOT / "native" / "ios" / "App.swift"
    swift_dst = ROOT / "ios" / "App" / "App" / "App.swift"
    if not swift_dst.exists():
        sys.exit("::error::ios/App/App/App.swift not found; run `npx cap add ios` first")
    shutil.copy2(swift_src, swift_dst)
    print("iOS: replaced App.swift")

    plist_path = ROOT / "ios" / "App" / "App" / "Info.plist"
    with plist_path.open("rb") as f:
        plist = plistlib.load(f)

    pdf_type = {
        "CFBundleTypeName": "PDF Document",
        "CFBundleTypeRole": "Editor",
        "LSHandlerRank": "Alternate",
        "LSItemContentTypes": ["com.adobe.pdf"],
    }
    types = plist.get("CFBundleDocumentTypes", [])
    if not any(
        "com.adobe.pdf" in (t.get("LSItemContentTypes") or []) for t in types
    ):
        types.append(pdf_type)
    plist["CFBundleDocumentTypes"] = types
    # Copy shared files into the app sandbox (Documents/Inbox) so the URL is readable
    plist["LSSupportsOpeningDocumentsInPlace"] = False

    with plist_path.open("wb") as f:
        plistlib.dump(plist, f)
    print("iOS: registered com.adobe.pdf in Info.plist (CFBundleDocumentTypes)")
    print("iOS: LSSupportsOpeningDocumentsInPlace = False")


def do_android():
    java_src = ROOT / "native" / "android" / "MainActivity.java"
    java_dst = (
        ROOT
        / "android"
        / "app"
        / "src"
        / "main"
        / "java"
        / "com"
        / "zuime"
        / "fillablepdf"
        / "MainActivity.java"
    )
    if not java_dst.parent.exists():
        sys.exit("::error::MainActivity.java dir not found; run `npx cap add android` first")
    shutil.copy2(java_src, java_dst)
    print("Android: replaced MainActivity.java")

    manifest = ROOT / "android" / "app" / "src" / "main" / "AndroidManifest.xml"
    s = manifest.read_text(encoding="utf-8")
    if "android.intent.action.VIEW" in s and "application/pdf" in s:
        print("Android: PDF intent-filters already present")
        return

    anchor = '<category android:name="android.intent.category.LAUNCHER" />'
    idx = s.find(anchor)
    if idx < 0:
        sys.exit("::error::Could not find LAUNCHER intent-filter in AndroidManifest.xml")
    close_at = s.find("</intent-filter>", idx)
    if close_at < 0:
        sys.exit("::error::Could not find closing </intent-filter> in AndroidManifest.xml")
    insert_at = close_at + len("</intent-filter>")

    filters = (
        "\n\n            <!-- Open PDFs shared from WeChat / Files / share sheet -->\n"
        "            <intent-filter>\n"
        '                <action android:name="android.intent.action.VIEW" />\n'
        '                <category android:name="android.intent.category.DEFAULT" />\n'
        '                <data android:mimeType="application/pdf" />\n'
        "            </intent-filter>\n"
        "            <intent-filter>\n"
        '                <action android:name="android.intent.action.SEND" />\n'
        '                <category android:name="android.intent.category.DEFAULT" />\n'
        '                <data android:mimeType="application/pdf" />\n'
        "            </intent-filter>"
    )
    s = s[:insert_at] + filters + s[insert_at:]
    manifest.write_text(s, encoding="utf-8")
    print("Android: added VIEW + SEND application/pdf intent-filters")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("ios", "android"):
        sys.exit("usage: enable_open_with.py <ios|android>")
    (do_ios if sys.argv[1] == "ios" else do_android)()
