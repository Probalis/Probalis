# Clé de signature de l'appli Android de Probalis (27/12/2026) — à lancer UNE SEULE FOIS, par le propriétaire.
# Crée la clé avec un mot de passe tiré au hasard (jamais affiché), en garde une copie dans Documents\Probalis-cle-android,
# et l'envoie dans les secrets GitHub du projet. L'empreinte publique (SHA-256) va dans la variable ANDROID_CERT_SHA256.
# Sans cette même clé, les membres ne pourront plus mettre l'appli à jour : garde le dossier de Documents en lieu sûr.
$ErrorActionPreference = "Stop"
$repo = "Probalis/Probalis"
$dir = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Probalis-cle-android"
$ks = Join-Path $dir "probalis.jks"
if (Test-Path $ks) { Write-Host "La clé existe déjà dans $dir : rien n'est refait." -ForegroundColor Yellow; exit 0 }
$keytool = Get-ChildItem "C:\Program Files\Java", "C:\Program Files\Android\Android Studio\jbr" -Recurse -Filter keytool.exe -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $keytool) { Write-Host "keytool introuvable (Java)." -ForegroundColor Red; exit 1 }
New-Item -ItemType Directory -Force $dir | Out-Null
$bytes = New-Object byte[] 24; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
$pw = [Convert]::ToBase64String($bytes) -replace '[+/=]', 'x'
& $keytool.FullName -genkeypair -keystore $ks -storetype PKCS12 -alias probalis -keyalg RSA -keysize 4096 -validity 36500 `
  -storepass $pw -keypass $pw -dname "CN=Probalis, O=Probalis, C=CM" | Out-Null
Set-Content -Path (Join-Path $dir "mot-de-passe.txt") -Value $pw -Encoding ascii
[Convert]::ToBase64String([IO.File]::ReadAllBytes($ks)) | gh secret set ANDROID_KEYSTORE_B64 --repo $repo
$pw | gh secret set ANDROID_KEYSTORE_PASSWORD --repo $repo
$sha = ((& $keytool.FullName -list -v -keystore $ks -storepass $pw -alias probalis | Select-String "SHA256:").ToString() -replace ".*SHA256:\s*", "").Trim()
gh variable set ANDROID_CERT_SHA256 --repo $repo --body $sha
Write-Host "C'est fait : clé créée, copie gardée dans $dir, secrets GitHub ajoutés." -ForegroundColor Green
