# 🌌 AstroStack

Empilement de paysages de nuit (*star stacking*) pour **macOS, Windows et Linux**, inspiré de
**Sequator**, **Starry Landscape Stacker** et **SharpStacker** :

- lecture des **RAW (CR2, CR3, DNG, NEF, ARW, ORF, RW2, RAF, PEF, SRW)** via LibRaw, et des TIFF/PNG/JPEG ;
- **alignement des étoiles** sur la 1ère image : corrélation de phase (grande dérive) puis appariement d'étoiles et **homographie RANSAC**, affinée par **ECC photométrique** sur le ciel, puis **warp local par thin-plate spline (TPS)** à partir des étoiles appariées réparties sur tout le champ — c'est ce qui corrige la **distorsion de l'objectif** et les traînées dans les **coins** (désactivable : case « Warp local (TPS) » / `--no-local`, ECC : `--no-ecc`) ;
- **avant-plan fixe** : vous peignez l'avant-plan (sol, arbres…) avec un **pinceau** comme dans un outil de retouche — le ciel est recalé et empilé, l'avant-plan reste net et empilé sans bouger, avec un raccord en fondu ;
- prise en compte des **darks** (master dark = moyenne), plus **flats** et **bias** optionnels —
  quand les lights et les darks sont des RAW, la soustraction se fait **sur le Bayer brut, avant
  dématriçage** (via `raw_image_visible`), avec gestion du black level par canal ;
- **masque ML (ONNX)** comme SharpStacker : bouton « Masque ML (ONNX) » qui segmente le ciel avec un
  SegFormer-B0 ADE20K en ONNX (4,4 Mo, téléchargé automatiquement depuis Hugging Face au premier lancement,
  sans bloquer l'application, vérifié puis gardé dans `~/.astrostack/`) — **probabilité softmax du canal « sky » remontée en cubique + lissée** (bords
  nets, sans blocs) — le masque reste **éditable au pinceau** (repeinture, gomme, seuil, inverser) ;
  en CLI : `--auto-mask ml` (nécessite `pip install onnxruntime`, extra `ml`) ;
- **sigma clipping** pour rejeter avions, satellites, lucioles ;
- **mode étoiles** après l'empilement : retire les étoiles du résultat ou d'une autre image,
  avec masque ciel peint ou généré par ONNX. Pour le résultat de l'empilement, **le masque
  d'avant-plan de l'empilement est repris automatiquement** (retouchable au pinceau) ;
- **marge d'empilement** réglable : élargit l'avant-plan uniquement pour l'empilement afin de
  limiter les fantômes autour des objets fixes (20 px par défaut dans l'interface, 5 px en CLI) ;
- **débruitage uniforme optionnel** du ciel et de l'avant-plan après empilement, réglable
  dans « Options d'empilement » ou avec `--post-denoise 0.2` (0 = désactivé) ;
- **débruitage chromatique ciblé sur l'avant-plan**, réglable dans « Options d'empilement »
  (50 % par défaut) ou avec `--fg-chroma 0.5` (désactivé par défaut en CLI ; nécessite un masque
  d'avant-plan) ;
- export **TIFF 16 bits** (linéaire) + aperçu PNG + masque PNG.

Langage : **Python** (choisi pour la maturité de `rawpy`/LibRaw et d'OpenCV, et PySide6 pour une vraie GUI
cross-platform Mac/Windows identique). Le cœur (alignement + stacking) est isolé du Qt et tourne aussi en CLI.

## Installation depuis les sources

> Pour simplement utiliser AstroStack, préférez les versions prêtes à installer (`.dmg`, `.exe`, `.deb`, `.rpm`,
> AppImage) : voir [Télécharger l'application](#télécharger-lapplication-sans-python).

Il faut **Python 3.10 ou plus récent** et `git`.

**Linux (Ubuntu 22.04+, Linux Mint 21+, Debian 12+)** — installer d'abord les bibliothèques système dont Qt a besoin
(sans elles, l'application s'arrête au démarrage avec une erreur `libEGL.so.1` ou `xcb`) :

```bash
sudo apt install git python3-venv libegl1 libgl1 libxcb-cursor0 libxcb-icccm4 libxcb-image0 \
    libxcb-keysyms1 libxcb-render-util0 libxcb-xkb1 libxkbcommon-x11-0
```

**macOS / Linux** :

```bash
git clone https://github.com/davidsanchez/AstroStack.git
cd AstroStack
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install onnxruntime   # facultatif : masque automatique (ONNX)
python run.py
```

**Windows** (invite de commandes) :

```bat
git clone https://github.com/davidsanchez/AstroStack.git
cd AstroStack
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install onnxruntime
python run.py
```

Aux lancements suivants, il suffit d'activer l'environnement (`source .venv/bin/activate` ou
`.venv\Scripts\activate`) dans le dossier `AstroStack`, puis de lancer `python run.py`.

> `rawpy` fournit des wheels précompilés (LibRaw inclus) pour macOS (Apple Silicon & Intel), Windows et Linux.

## Utilisation (GUI)

```bash
python run.py
```

1. **Ajouter** les lights (RAW) — l'image centrale est la référence par défaut ; cliquez sur une autre image pour la choisir — puis les **darks** (ISO/exposition/température proches des lights).
2. Dans l'onglet **Référence**, peignez l'**avant-plan** en rouge (pinceau réglable, gomme, masque automatique, inverser, effacer). Avec **S'arrêter aux bords** (touche `B`), le trait reste du côté où il commence et ne déborde pas sur le ciel ; décochez pour peindre tout le disque. `Ctrl+Z` annule la dernière action sur le masque, `Ctrl+Maj+Z` la rétablit.
3. Choisissez le dossier de sortie avec **Choisir…** ; **Ouvrir** permet de l'afficher dans le gestionnaire de fichiers.
4. En mode simple, réglez au besoin la **marge d'empilement** (20 px par défaut). **Écrire aussi un TIFF étiré** est coché par défaut ; décochez-le si vous ne souhaitez pas cette version prête à regarder. La marge élargit l'avant-plan pour l'empilement uniquement ; elle ne change ni le masque exporté ni la correction de pollution lumineuse.
5. **« Lancer l'empilement »**, toujours visible en bas du panneau, crée un TIFF linéaire nommé d'après l'image de référence, suivi de `_Astrostack`, ainsi qu'un aperçu PNG et un masque PNG. Si le nom existe déjà, un numéro est ajouté pour éviter l'écrasement. Le TIFF étiré est créé par défaut dans l'interface. En CLI, il faut préciser `--stretched-tif`.

### Retirer les étoiles

Après l'empilement, passez de **Empilement** à **Mode étoiles** en haut de la fenêtre. Choisissez le résultat de l'empilement ou une autre
image, puis peignez en rouge les éléments d'avant-plan à protéger (ou utilisez le masque automatique
ONNX). **Pour le résultat de l'empilement, le masque d'avant-plan utilisé pour empiler est repris
automatiquement** : retouchez-le au pinceau si besoin (« Recharger » le remet à l'identique). Pour une
autre image, le masque est à peindre ou à générer. Cliquez sur
**Retirer les étoiles** pour enregistrer l'image sans étoiles, les étoiles extraites et le masque.
Par défaut, le résultat de l'empilement est traité **non étiré (linéaire)** : les étoiles sont détectées
sur une copie étirée mais retirées de l'image linéaire, et les TIFF de sortie restent linéaires (l'aperçu
est étiré). Cochez **Traiter l'image étirée** pour travailler sur l'image étirée ; les fichiers portent
alors le suffixe `_etire` (ex. `IMG_0001_Astrostack_etire_sansetoiles.tif`).

Le choix **Simple / Expert** règle le nombre de réglages affichés. Le bouton **Réinitialiser**, en haut à droite, retire les images, masques et aperçus et restaure les paramètres de traitement et de pollution lumineuse par défaut. Le dossier de sortie et les fichiers exportés sont conservés.

## Utilisation (CLI, sans GUI)

```bash
python -m astrostack.cli --lights-dir ./lights --darks-dir ./darks \
    --mask masque.png --out resultat.tif --mode sigma --kappa 2.5
```

(`--mask` : PNG 8 bits, 255 = avant-plan. Sans `--mask`, tout le ciel est aligné/empilé.)
`--post-denoise` applique les débruitages chromatique puis de luminance à toute l'image
(0 à 1, désactivé par défaut). `--fg-chroma` réduit le bruit chromatique du seul avant-plan
sans lisser le ciel (0 à 1, désactivé par défaut ; fournir `--mask` ou générer un masque).

## Comment ça marche

```
RAW/TIFF ──► calibration (bias? dark! flat?) ──► RGB linéaire 16 bits
                                                        │
                       ┌────────────────────────────────┘
                       ▼
              détection d'étoiles (zone ciel = hors masque)
                       │
                       ▼
     alignement : corrélation de phase (grande dérive) puis appariement d'étoiles
     + HOMOGRAPHIE RANSAC + affinage ECC sur le ciel (échelle réduite, puis
     remise à pleine résolution)  ──► homographie 3x3 frame→référence
                       │
                       ▼
              warp du ciel + sigma clipping + moyenne ; avant-plan empilé tel quel
                       │
                       ▼
              composition  =  ciel_recalé * (1-masque)  +  avant_plan * masque   (masque flouté)
                       │
                       ▼
                 TIFF 16 bits
```

- Le masque peint est redimensionné à la résolution de travail puis **flouté** (feathering) pour un raccord sans couture.
- **Toutes les images sont automatiquement redimensionnées sur la 1ère light** (la référence, dans l'ordre de la liste) : lights, darks, flats, bias et masque. Un fichier de taille différente (autre appareil, JPEG, etc.) ne fait plus planter le programme. Si un fichier est illisible, le message d'erreur nomme le fichier concerné.
- Option **résolution de travail** (100/50/25 %) pour limiter la RAM sur les gros capteurs.
- **Mémoire** : elle ne dépend presque pas du nombre d'images (moins de 1 Mo par pose pour le recalage). Compter environ
  3 Go pour des images de 15 Mpx à 100 % ; les images déjà lues sont gardées en plus si la mémoire disponible le permet
  (8 Go au maximum), sinon elles sont relues. Chaque image est lue au plus trois fois (alignement, moyenne, sigma clipping).

## Test

```bash
pip install numpy opencv-python-headless imageio tifffile   # pas besoin de rawpy ni Qt
python tests/test_synthetic.py
```

Génère une scène synthétique (ciel étoilé + sol), 6 poses bruitées/décalées + un dark, et vérifie
l'alignement, le repli par corrélation de phase, la soustraction du dark, la réduction du bruit et la
fixité de l'avant-plan.

## Télécharger l'application (sans Python)

Les versions prêtes à installer sont publiées dans la page **Releases** du dépôt :

- **macOS (Apple Silicon)** : `AstroStack-<version>-macos-arm64.dmg` → ouvrir, glisser `AstroStack` dans `Applications`.
  L'application n'est pas encore signée par Apple : au premier lancement, faire un clic droit sur l'app → **Ouvrir**
  (ou : `xattr -dr com.apple.quarantine /Applications/AstroStack.app`).
- **Windows (64 bits)** : `AstroStack-Setup-<version>.exe` → lancer l'installeur. SmartScreen peut afficher un
  avertissement (« éditeur inconnu ») : **Informations complémentaires → Exécuter quand même**.
  Le **Contrôle intelligent des applications** (Smart App Control) de Windows 11 est plus strict : il vérifie
  chaque fichier de l'application (exe, dll, pyd) et n'offre **aucun** bouton pour passer outre. Tant que la
  version installée n'est pas signée, il faut soit le désactiver (**Sécurité Windows → Contrôle des applications
  et du navigateur → Paramètres du Contrôle intelligent des applications → Désactivé** ; selon la version de Windows,
  le réactiver ensuite peut exiger une réinstallation), soit attendre une version signée.
- **Linux (64 bits, x86_64)** — glibc 2.35 ou plus récente (Ubuntu 22.04, Debian 12, Fedora récente…) :
  - **Ubuntu, Debian, Mint** : `sudo apt install ./AstroStack-<version>-linux-x86_64.deb`
  - **Fedora** : `sudo dnf install ./AstroStack-<version>-linux-x86_64.rpm`
  - **openSUSE** (non testé) : `sudo zypper install --allow-unsigned-rpm ./AstroStack-<version>-linux-x86_64.rpm`
  - **Autres distributions, sans installation** : `chmod +x AstroStack-<version>-linux-x86_64.AppImage`, puis le lancer.
    Si le système n'a pas FUSE : ajouter `--appimage-extract-and-run`.

  Le .deb et le .rpm ajoutent AstroStack au menu et la commande `astrostack`. Pas de mise à jour automatique :
  installer le paquet de la nouvelle version par-dessus.
- **Avec Python (3.10 ou plus, tous systèmes)** : installe aussi la ligne de commande `astrostack-cli`.
  ```bash
  pipx install "astrostack[ml] @ git+https://github.com/davidsanchez/AstroStack"
  ```

Le masque ML (ONNX) est inclus ; son modèle (~14 Mo) est téléchargé au premier usage.

### Code signing policy

Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by
[SignPath Foundation](https://signpath.org).

- Auteurs, relecteurs et approbateurs (committers, reviewers, approvers) : David Sanchez
  ([@davidsanchez](https://github.com/davidsanchez)).
- Seuls les binaires construits par GitHub Actions depuis ce dépôt sont signés (`AstroStack.exe` et
  l'installeur), après approbation manuelle de chaque release.

**Confidentialité** : AstroStack ne transmet aucune donnée personnelle ni aucune image. La seule connexion
réseau est le téléchargement, au premier usage du masque ML, du modèle ONNX public
(`Xenova/segformer-b0-finetuned-ade-512-512` sur Hugging Face) ; l'adresse peut être changée avec
`ASTROSTACK_ONNX_URL`. L'application se désinstalle depuis les Paramètres de Windows.

## Publier une nouvelle version (build automatique)

1. Mettre à jour la version dans `astrostack/__init__.py` (`__version__`) et `pyproject.toml`.
2. Créer et pousser un tag : `git tag v2.0.0 && git push origin v2.0.0`.
3. GitHub Actions (`.github/workflows/release.yml`) compile l'application sur macOS et Windows, puis crée la
   Release avec le `.dmg` et l'installeur `.exe`. Le même workflow peut être lancé à la main depuis
   l'onglet **Actions** (sans créer de Release, les fichiers sont dans les artefacts du run).

### Signature Windows (SignPath Foundation)

Les releases Windows sont signées gratuitement par [SignPath Foundation](https://signpath.org) (voir
« Code signing policy » plus bas). La signature s'active dès que le secret `SIGNPATH_API_TOKEN` existe ;
sinon le build continue sans signer et affiche un avertissement. À créer dans
**Settings → Secrets and variables → Actions** :

| Nom | Type | Contenu |
|---|---|---|
| `SIGNPATH_API_TOKEN` | secret | jeton d'API de l'utilisateur CI SignPath (rôle « submitter ») |
| `SIGNPATH_ORGANIZATION_ID` | variable | identifiant de l'organisation SignPath |
| `SIGNPATH_PROJECT_SLUG` | variable (facultative) | slug du projet SignPath (défaut `astrostack`) |
| `SIGNPATH_APP_CONFIG_SLUG` | variable (facultative) | configuration d'artefact de l'exe (défaut `app`) |
| `SIGNPATH_SETUP_CONFIG_SLUG` | variable (facultative) | configuration d'artefact de l'installeur (défaut `installer`) |
| `SIGNPATH_SIGNING_POLICY_SLUG` | variable (facultative) | force une politique ; sinon `release-signing` pour les tags `v*` et `test-signing` pour les tags `-test` et les lancements manuels |

Déroulement : PyInstaller → envoi d'`AstroStack.exe` à SignPath (configuration
[`packaging/signpath/app.xml`](packaging/signpath/app.xml)) → installeur Inno Setup → envoi de l'installeur
([`packaging/signpath/installer.xml`](packaging/signpath/installer.xml)). Avec `release-signing`, chaque
demande attend l'approbation manuelle dans SignPath (2 par release). Le nom de produit et la version
(`__version__`) sont écrits dans les deux exe et vérifiés par SignPath.

Limites : SignPath Foundation ne signe que les binaires construits depuis le code du projet. Les DLL/pyd
tiers sont livrés tels quels (beaucoup sont déjà signés par leur éditeur : Python, Qt, onnxruntime ; la
liste des non signés est dans le résumé de chaque run) et le désinstalleur n'est pas signé.
`packaging/sign_windows.ps1` permet de tout signer avec son propre certificat RSA (voir son en-tête).

L'icône est générée par `packaging/make_icons.py` (source : `packaging/icon.png`, redessinable avec `--draw`).

### Compiler localement

```bash
pip install -r requirements.txt onnxruntime pyinstaller
python packaging/make_icons.py
pyinstaller --noconfirm packaging/astrostack.spec
# macOS : dist/AstroStack.app   Windows : dist/AstroStack/AstroStack.exe
# (installeur Windows : ISCC /DAppVersion=2.0.0 packaging\astrostack.iss)
# Linux : dist/AstroStack/AstroStack, puis .deb, .rpm et AppImage :
#   packaging/linux/build_packages.sh 2.3.0
```

## Historique

Le détail de chaque version est dans [CHANGELOG.md](CHANGELOG.md).

## Limites connues et pistes d'évolution

- Le modèle du masque ML n'est pas livré avec AstroStack et ne suit pas sa licence GPL-3.0 : il dérive de [SegFormer (NVIDIA)](https://github.com/NVlabs/SegFormer), dont la licence limite l'usage à un cadre non commercial.
- Si la référence est un RAW mais qu'un fichier de calibration est un TIFF/PNG, tout repasse en calibration post-dématriçage (log : message explicite).
- Le masque ML segmente la classe « sky » d'ADE20K (indice 2) : sur des scènes de nuit très sombres, prévoir à retoucher au pinceau (c'est fait pour). Modèle surchargeable via `ASTROSTACK_ONNX_MODEL` / `ASTROSTACK_ONNX_URL`.
- Pas encore de : mode comète, star trails, export FITS. Le CLI est pensé pour ça.
- Rust/C++ : le cœur `stars.py` + `stacker.py` se traduit directement (OpenCV a des bindings Rust/C++) si besoin de performances/exécutable natif unique.

## Structure

```
astrostack/
  rawio.py       lecture RAW (rawpy) ; calibration Bayer brut (dark/bias/flat avant dématriçage)
                 ou post-dématriçage ; sortie RGB linéaire 16 bits
  stars.py       détection d'étoiles, corrélation de phase, appariement (ratio de Lowe),
                 homographie RANSAC + affinage ECC + warp local TPS (distorsion), remise
                 à pleine résolution
  stacker.py     empilement à mémoire bornée : ciel recalé + sigma clipping,
                 avant-plan fixe, raccord fondu
  lpcorrect.py   correction de la pollution lumineuse (fond polynomial robuste, forme commune)
  pipeline.py    run_pipeline() : orchestration complète, export TIFF 16 bits + aperçus
  mlmask.py      masque ML ONNX (SegFormer ADE20K, sky=classe 2), téléchargeable
  memory.py      mémoire disponible, détection des manques de mémoire
  imaging.py     tonemapping pour les aperçus
  preview.py     conversions d'image pour l'affichage Qt
  cli.py         ligne de commande (--auto-mask heuristic|ml)
  mainwindow.py  fenêtre principale (Qt) : panneaux, actions, aperçus
  maskwidget.py  éditeur de masque au pinceau (Qt)
  smartbrush.py  pinceau qui s'arrête aux bords (sauts de luminosité)
  zoomview.py    zoom et centrage des aperçus (Qt)
  widgets.py     widgets réutilisables (sections repliables)
  worker.py      thread de calcul (Qt), annulable
  theme.py       feuille de style sombre (Qt)
tests/           tests unitaires et synthétiques (python -m pytest tests)
CHANGELOG.md     historique des versions
```
