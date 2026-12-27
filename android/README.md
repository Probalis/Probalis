# Appli Android de Probalis (27/12/2026)

Coque « Trusted Web Activity » : l'appli ouvre https://probalis.online/app/ en plein écran dans Chrome (sans barre
d'adresse), avec l'icône, l'écran de lancement et les notifications de Probalis. Tout le contenu vient du site : une
mise à jour du site arrive dans l'appli sans rien réinstaller. Un nouvel APK n'est utile que pour changer la coque
(icône, nom, droits du téléphone).

- Version : `probalis/app_version.json` (`code` augmente de 1 à chaque nouvel APK, `name` est montré aux membres).
- Fabrication : GitHub Actions → « Appli Android » (`.github/workflows/android.yml`) ; l'APK signé est publié dans
  une « release » GitHub `android-v<name>`, puis copié par la construction du site dans `/telecharger/probalis.apk`.
- Signature : clé dans les secrets GitHub `ANDROID_KEYSTORE_B64` et `ANDROID_KEYSTORE_PASSWORD`, créés une seule fois
  par le propriétaire avec `scripts/cle-android.ps1` (copie de sauvegarde dans Documents). Sans la même clé, les
  membres ne peuvent plus mettre l'appli à jour : ne jamais la perdre.
- Lien appli ↔ site : empreinte SHA-256 de la clé dans la variable GitHub `ANDROID_CERT_SHA256`, publiée dans
  `/.well-known/assetlinks.json` (sinon une barre d'adresse s'affiche en haut de l'appli).
