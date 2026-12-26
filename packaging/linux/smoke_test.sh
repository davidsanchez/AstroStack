#!/usr/bin/env bash
# L'application s'ouvre-t-elle ? Elle doit rester en vie 15 s sur un écran virtuel (Xvfb).
#   packaging/linux/smoke_test.sh astrostack
set -euo pipefail
TMP=$(mktemp -d)
# -displayfd : Xvfb choisit un écran libre et n'écrit son numéro qu'une fois prêt
Xvfb -displayfd 3 -screen 0 1400x900x24 3>"$TMP/display" >/dev/null 2>&1 &
XVFB=$!
trap 'kill $XVFB 2>/dev/null || true; rm -rf "$TMP"' EXIT
for _ in $(seq 50); do [ -s "$TMP/display" ] && break; sleep 0.2; done
[ -s "$TMP/display" ] || { echo "Échec : Xvfb n'a pas démarré." >&2; exit 1; }
code=0
# xcb imposé : une bibliothèque Qt/X11 manquante doit faire échouer le test
DISPLAY=":$(cat "$TMP/display")" QT_QPA_PLATFORM=xcb timeout 15 "$@" || code=$?
[ "$code" -eq 124 ] || { echo "Échec : arrêt prématuré de « $* » (code $code)." >&2; exit 1; }
echo "OK : « $* » démarre."
