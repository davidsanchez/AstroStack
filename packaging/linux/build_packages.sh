#!/usr/bin/env bash
# Paquets Linux à partir du build PyInstaller : .deb, .rpm et AppImage dans dist/.
#
# Depuis la racine du dépôt, après make_icons.py et pyinstaller :
#   packaging/linux/build_packages.sh 2.3.0
set -euo pipefail
cd "$(dirname "$0")/../.."

VERSION="${1:?version attendue, ex. 2.3.0}"
NFPM_VERSION=2.46.0
NFPM_SHA=43b4cb72cde2d6e61c02e5b330e3276882252bf67c057e089957f9dbd2c8de42
APPIMAGETOOL_VERSION=1.9.1
APPIMAGETOOL_SHA=ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0

# Un numéro de paquet commence par un chiffre ; « ~ » classe les builds de test avant la version finale.
case "$VERSION" in
  [0-9]*) PKG_VERSION="${VERSION//-/\~}" ;;
  *) PKG_VERSION="0~${VERSION//-/.}" ;;
esac
export PKG_VERSION
[ -x dist/AstroStack/AstroStack ] || { echo "dist/AstroStack absent : lancer pyinstaller d'abord." >&2; exit 1; }

TOOLS=packaging/build/tools
mkdir -p "$TOOLS"
fetch() {   # url, sha256, destination
  [ -f "$3" ] || curl -fsSL --retry 3 -o "$3" "$1"
  echo "$2  $3" | sha256sum -c --quiet -
}
fetch "https://github.com/goreleaser/nfpm/releases/download/v$NFPM_VERSION/nfpm_${NFPM_VERSION}_Linux_x86_64.tar.gz" "$NFPM_SHA" "$TOOLS/nfpm.tar.gz"
fetch "https://github.com/AppImage/appimagetool/releases/download/$APPIMAGETOOL_VERSION/appimagetool-x86_64.AppImage" "$APPIMAGETOOL_SHA" "$TOOLS/appimagetool"
tar -xzf "$TOOLS/nfpm.tar.gz" -C "$TOOLS" nfpm
chmod +x "$TOOLS/appimagetool"

BASE="dist/AstroStack-$VERSION-linux-x86_64"
"$TOOLS/nfpm" package -f packaging/linux/nfpm.yaml -p deb -t "$BASE.deb"
"$TOOLS/nfpm" package -f packaging/linux/nfpm.yaml -p rpm -t "$BASE.rpm"

APPDIR=packaging/build/AstroStack.AppDir
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/share/icons" "$APPDIR/usr/share/applications"
cp -a dist/AstroStack "$APPDIR/app"
ln -s app/AstroStack "$APPDIR/AppRun"
cp -a packaging/build/hicolor "$APPDIR/usr/share/icons/"
cp packaging/linux/astrostack.desktop "$APPDIR/usr/share/applications/"
ln -s usr/share/applications/astrostack.desktop "$APPDIR/astrostack.desktop"
cp packaging/build/hicolor/256x256/apps/astrostack.png "$APPDIR/astrostack.png"
ln -s astrostack.png "$APPDIR/.DirIcon"
# pas de FUSE dans un conteneur : appimagetool se décompresse au lieu de se monter
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$TOOLS/appimagetool" --no-appstream "$APPDIR" "$BASE.AppImage"

ls -lh dist/AstroStack-*-linux-*
