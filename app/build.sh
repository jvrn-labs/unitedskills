#!/bin/bash
# Builds "Unitedskills.app" and installs it to /Applications. Re-run after editing server.py / index.html.
set -euo pipefail
cd "$(dirname "$0")"
SRC=..; APP="build/Unitedskills.app"
rm -rf build && mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/server" build/icon.iconset
swiftc -O -target "$(uname -m)-apple-macos12.0" -o "$APP/Contents/MacOS/Unitedskills" main.swift
cp icon-1024.png build/icon.png   # brand icon (rendered from ../brand/unitedskills-icon.svg)
for s in 16 32 128 256 512; do
  sips -z $s $s build/icon.png --out build/icon.iconset/icon_${s}x${s}.png >/dev/null
  sips -z $((s*2)) $((s*2)) build/icon.png --out build/icon.iconset/icon_${s}x${s}@2x.png >/dev/null
done
iconutil -c icns build/icon.iconset -o "$APP/Contents/Resources/AppIcon.icns"
cp $SRC/server.py $SRC/index.html $SRC/extra_sources.json "$APP/Contents/Resources/server/"
cat > "$APP/Contents/Info.plist" <<PL
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Unitedskills</string><key>CFBundleDisplayName</key><string>Unitedskills</string>
<key>CFBundleIdentifier</key><string>com.unitedskills.app</string><key>CFBundleExecutable</key><string>Unitedskills</string>
<key>CFBundleIconFile</key><string>AppIcon</string><key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string><key>LSMinimumSystemVersion</key><string>12.0</string>
<key>NSHighResolutionCapable</key><true/><key>LSApplicationCategoryType</key><string>public.app-category.developer-tools</string>
</dict></plist>
PL
codesign --force --deep -s - "$APP"
osascript -e 'tell application "Unitedskills" to quit' 2>/dev/null || true
rm -rf "/Applications/Unitedskills.app"; cp -R "$APP" /Applications/
echo "Installed: /Applications/Unitedskills.app"
