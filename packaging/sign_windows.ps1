<#
.SYNOPSIS
    Signe en Authenticode tous les binaires Windows (*.exe, *.dll, *.pyd) d'un fichier ou d'un dossier.

.DESCRIPTION
    Le Contrôle intelligent des applications (Smart App Control) de Windows 11 vérifie chaque binaire
    chargé, pas seulement l'installeur : il faut donc signer tout le contenu de dist\AstroStack.

    - Un dossier est parcouru récursivement (*.exe, *.dll, *.pyd).
    - Un fichier passé directement est signé quelle que soit son extension (Inno Setup transmet par
      exemple le désinstalleur sous un nom temporaire).
    - Les fichiers déjà signés avec une signature valide (python312.dll, DLL Qt, onnxruntime…) sont
      laissés tels quels.
    - Code de sortie 1 si au moins un binaire reste sans signature valide.

    Configuration par variables d'environnement (aucune n'est affichée dans les logs) :
      SIGN_TIMESTAMP_URL  serveur d'horodatage RFC 3161 (défaut : http://timestamp.digicert.com)
      SIGN_EXTRA_ARGS     options de certificat passées à signtool, par exemple
                            /sha1 <empreinte>                      (certificat dans le magasin Windows)
                            /f C:\chemin\cert.pfx /p <mot de passe> (fichier PFX ; à éviter en CI)
                            /dlib <Azure.CodeSigning.Dlib.dll> /dmdf <metadata.json>  (Azure Trusted Signing)
                          Les valeurs contenant des espaces se mettent entre guillemets doubles.
      SIGNTOOL_PATH       chemin explicite de signtool.exe (sinon PATH, puis Windows SDK)

    Le certificat doit être RSA : Smart App Control refuse les signatures ECC.

    La CI de release signe avec SignPath Foundation (voir release.yml) ; ce script sert à signer avec
    son propre certificat (signature locale, ou CI si l'on passe un jour à un certificat à son nom).

.EXAMPLE
    pwsh -File packaging\sign_windows.ps1 dist\AstroStack
.EXAMPLE
    pwsh -File packaging\sign_windows.ps1 dist\AstroStack-Setup-2.0.1.exe
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Path
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$Extensions = @('.exe', '.dll', '.pyd')

function Find-SignTool {
    if ($env:SIGNTOOL_PATH) {
        if (Test-Path -LiteralPath $env:SIGNTOOL_PATH) { return $env:SIGNTOOL_PATH }
        throw "SIGNTOOL_PATH ne pointe pas vers un fichier existant."
    }
    $cmd = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }

    # Windows SDK (présent sur les runners windows-latest) : Windows Kits\10\bin\<version>\<arch>\signtool.exe
    $arch = switch ($env:PROCESSOR_ARCHITECTURE) { 'ARM64' { 'arm64' } 'x86' { 'x86' } default { 'x64' } }
    $roots = @("${env:ProgramFiles(x86)}\Windows Kits\10\bin", "$env:ProgramFiles\Windows Kits\10\bin") |
        Where-Object { $_ -and (Test-Path -LiteralPath $_) }
    $candidates = foreach ($root in $roots) {
        Get-ChildItem -LiteralPath $root -Recurse -Filter signtool.exe -File -ErrorAction SilentlyContinue |
            Where-Object { $_.Directory.Name -eq $arch }
    }
    $best = $candidates | Sort-Object -Descending -Property @{
        Expression = { $v = $null; if ([version]::TryParse($_.Directory.Parent.Name, [ref]$v)) { $v } else { [version]'0.0' } }
    } | Select-Object -First 1
    if ($best) { return $best.FullName }
    throw "signtool.exe introuvable : installez le Windows SDK ou définissez SIGNTOOL_PATH."
}

function Split-SignArgs([string]$Text) {
    # Découpe "a b ""c d""" en a / b / c d (guillemets doubles pour les valeurs avec espaces).
    if ([string]::IsNullOrWhiteSpace($Text)) { return }
    foreach ($m in [regex]::Matches($Text, '"([^"]*)"|(\S+)')) {
        if ($m.Groups[1].Success) { $m.Groups[1].Value } else { $m.Groups[2].Value }
    }
}

function Test-ValidSignature([string]$File) {
    (Get-AuthenticodeSignature -LiteralPath $File).Status -eq 'Valid'
}

function Sign-One {
    <#
        Signe UN fichier. Renvoie $true si signtool a réussi.
        C'est le seul endroit à modifier pour changer de fournisseur de certificat.
        La ligne de commande n'est jamais affichée : SIGN_EXTRA_ARGS peut contenir un mot de passe.
    #>
    param([Parameter(Mandatory = $true)][string]$File)

    $timestamp = if ($env:SIGN_TIMESTAMP_URL) { $env:SIGN_TIMESTAMP_URL } else { 'http://timestamp.digicert.com' }

    # ------------------------------------------------------------------------------------------------
    # ADAPTER ICI selon le fournisseur du certificat (RSA obligatoire) :
    #
    # * Certificat dans le magasin Windows (PFX importé par la CI, carte à puce, jeton USB) :
    #     SIGN_EXTRA_ARGS = "/sha1 <empreinte du certificat>"   -> rien à changer ici.
    #
    # * Certum (certificat « Open Source Code Signing » ou standard) :
    #     SimplySign Desktop (cloud) ou le lecteur de carte expose le certificat dans le magasin Windows
    #     -> SIGN_EXTRA_ARGS = "/sha1 <empreinte>", SIGN_TIMESTAMP_URL = http://time.certum.pl
    #     SimplySign demande une connexion par code à usage unique (application mobile) : pratique en
    #     signature locale, difficile à automatiser sur un runner GitHub.
    #
    # * SSL.com eSigner :
    #     - avec eSigner CKA (certificat cloud monté dans le magasin Windows) :
    #       SIGN_EXTRA_ARGS = "/sha1 <empreinte>", SIGN_TIMESTAMP_URL = http://ts.ssl.com ;
    #     - avec CodeSignTool : remplacer l'appel signtool ci-dessous par
    #         & "$env:CODESIGNTOOL_DIR\CodeSignTool.bat" sign -username="$env:ES_USERNAME" `
    #           -password="$env:ES_PASSWORD" -credential_id="$env:ES_CREDENTIAL_ID" `
    #           -totp_secret="$env:ES_TOTP_SECRET" -input_file_path="$File" -override
    #       (CodeSignTool horodate lui-même ; garder le contrôle de $LASTEXITCODE).
    #
    # * Azure Trusted Signing (Microsoft) :
    #     SIGN_EXTRA_ARGS = '/dlib "<...>\Azure.CodeSigning.Dlib.dll" /dmdf "<...>\metadata.json"'
    #     SIGN_TIMESTAMP_URL = http://timestamp.acs.microsoft.com
    #
    # * SignPath Foundation (utilisé par la CI de release, voir release.yml et packaging/signpath/) :
    #     la signature se fait chez SignPath, pas sur le runner, et seuls AstroStack.exe et
    #     l'installeur y sont envoyés. Ce script n'est pas utilisé dans ce cas.
    # ------------------------------------------------------------------------------------------------
    $signArgs = @('sign', '/fd', 'sha256', '/tr', $timestamp, '/td', 'sha256') +
                @(Split-SignArgs $env:SIGN_EXTRA_ARGS) +
                @($File)

    # Les serveurs d'horodatage échouent parfois ponctuellement : jusqu'à 3 essais.
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        $output = & $script:SignTool @signArgs 2>&1
        if ($LASTEXITCODE -eq 0) { return $true }
        Write-Host "    essai $attempt/3 échoué (code $LASTEXITCODE)"
        # signtool ne recopie pas ses arguments dans ses messages : on peut afficher sa sortie.
        $output | ForEach-Object { Write-Host "      $_" }
        if ($attempt -lt 3) { Start-Sleep -Seconds (5 * $attempt) }
    }
    return $false
}

# --- Fichiers à traiter -------------------------------------------------------------------------------
if (-not (Test-Path -LiteralPath $Path)) { throw "Chemin introuvable : $Path" }
$item = Get-Item -LiteralPath $Path
if ($item.PSIsContainer) {
    $files = @(Get-ChildItem -LiteralPath $item.FullName -Recurse -File |
        Where-Object { $Extensions -contains $_.Extension.ToLowerInvariant() } |
        Sort-Object FullName)
} else {
    $files = @($item)
}
if ($files.Count -eq 0) {
    Write-Host "Aucun binaire (*.exe, *.dll, *.pyd) trouvé dans $Path."
    exit 0
}

$script:SignTool = Find-SignTool
Write-Host "signtool : $script:SignTool"
Write-Host "$($files.Count) binaire(s) à examiner dans $($item.FullName)"

$signed = 0
$already = 0
$failed = New-Object System.Collections.Generic.List[string]

foreach ($f in $files) {
    $rel = if ($item.PSIsContainer) { $f.FullName.Substring($item.FullName.Length).TrimStart('\', '/') } else { $f.Name }
    if (Test-ValidSignature $f.FullName) {
        $already++
        Write-Verbose "déjà signé : $rel"
        continue
    }
    Write-Host "signature : $rel"
    if ((Sign-One -File $f.FullName) -and (Test-ValidSignature $f.FullName)) {
        $signed++
    } else {
        $failed.Add($rel)
    }
}

# --- Résumé -------------------------------------------------------------------------------------------
Write-Host ''
Write-Host '===== Signature Authenticode ====='
Write-Host ("  signés        : {0}" -f $signed)
Write-Host ("  déjà signés   : {0}" -f $already)
Write-Host ("  échecs        : {0}" -f $failed.Count)

# Contrôle final indépendant : aucun binaire ne doit rester sans signature valide.
$unsigned = @($files | Where-Object { -not (Test-ValidSignature $_.FullName) })
if ($unsigned.Count -gt 0) {
    Write-Host ''
    Write-Host "Binaires sans signature valide ($($unsigned.Count)) :"
    foreach ($u in $unsigned) {
        Write-Host ("  [{0}] {1}" -f (Get-AuthenticodeSignature -LiteralPath $u.FullName).Status, $u.FullName)
    }
    exit 1
}
Write-Host 'Tous les binaires ont une signature valide.'
exit 0
