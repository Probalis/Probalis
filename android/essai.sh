#!/usr/bin/env bash
# Essai de la vraie appli Android sur un téléphone virtuel (29/12/2026), lancé par .github/workflows/android.yml.
# Installe l'APK, l'ouvre, et vérifie que Probalis s'affiche dans l'appli elle-même (pas dans Chrome), que le
# pont « ProbalisAndroid » répond, et prend des captures (dossier captures/).
set -u
APK="$1"
PKG=online.probalis.app
mkdir -p captures
fail() { echo "::error::$1"; adb logcat -d -s Probalis:* AndroidRuntime:E chromium:E | tail -80; exit 1; }

adb install -r "$APK" || fail "installation refusée"

# Le téléphone virtuel met parfois du temps à avoir Internet : on attend qu'il joigne probalis.online
for i in $(seq 1 45); do
  if adb shell "ping -c 1 -W 2 probalis.online" >/dev/null 2>&1 || adb shell "curl -sI https://probalis.online" 2>/dev/null | grep -q "HTTP"; then echo "Internet prêt"; break; fi
  sleep 2
done
adb logcat -c
adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1 || fail "l'appli ne s'ouvre pas"

ok=""
for i in $(seq 1 60); do
  sleep 2
  if adb logcat -d -s Probalis:I | grep -q "page https://probalis.online/"; then ok=1; break; fi
done
adb exec-out screencap -p > captures/1-ouverture.png
[ -n "$ok" ] || fail "Probalis ne s'est pas affiché en 2 minutes"
adb logcat -d -s Probalis:I | grep "page " | tail -5

# L'appli doit être au premier plan (pas Chrome)
top=$(adb shell dumpsys activity activities | grep -m1 -E "topResumedActivity|mResumedActivity" || true)
echo "$top"
echo "$top" | grep -qE "$PKG/\.(MainActivity|StartActivity)" || fail "ce n'est pas l'appli qui est au premier plan"

# Pas de plantage
if adb logcat -d -s AndroidRuntime:E | grep -q "FATAL EXCEPTION"; then fail "l'appli a planté"; fi

sleep 8
adb exec-out screencap -p > captures/2-apres-10s.png
echo "Essai réussi"
