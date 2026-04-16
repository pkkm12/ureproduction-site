# BEATMAKERKILLER - Guide d'Installation

## Prerequis (2 logiciels gratuits)

**Python** : https://www.python.org/downloads/
- Telecharge et installe
- COCHE "Add Python to PATH" pendant l'installation

**Node.js** : https://nodejs.org/
- Telecharge la version LTS et installe

## Installation (3 etapes)

### 1. Telecharge le projet
Dezippe-le dans un dossier simple, par exemple :
```
C:\BeatmakerKiller\
```
(evite OneDrive ou les chemins longs)

### 2. Build (une seule fois)
Double-clique sur `desktop/build.bat`
Attends 3-5 minutes.

### 3. Lance l'application
Double-clique sur `desktop/start.bat`
Ton navigateur s'ouvre automatiquement.

## Utilisation

1. Importe tes sons WAV (drag & drop ou clic)
2. Choisis mood, BPM, style
3. Clique GENERER (rapide) ou MODE ELITE (meilleure qualite, 2-4 min)
4. Exporte en ZIP (master + stems + MIDI)

## Modes disponibles

- **GENERER** : 1 beat rapide (~10s)
- **x3** : 3 beats, garde le meilleur (~45s)
- **QUALITE MAX** : 5 candidats, selectionne + ameliore (~75s)
- **BEATMAKER HUMAIN** : Pipeline complet 6 phases (~90s)
- **MODE ELITE** : 16 candidats, 2 rounds, ultra-selectif (~2-4 min)

## Toggles

- **PRO** : Mode professionnel avance
- **IMPACT** : Drops plus forts, silences, contrastes
- **SIGNATURE** : Hook renforce, grace notes, breaks

## IA (optionnel)

Pour les compositions IA (melodies generees par intelligence artificielle) :
1. Va sur https://platform.openai.com/api-keys
2. Cree une cle API
3. Ouvre `backend/.env.desktop` avec le Bloc-notes
4. Ajoute : `OPENAI_API_KEY=sk-ta-cle-ici`

Sans cle, l'app fonctionne avec des compositions aleatoires.

## Problemes courants

**"Python n'est pas reconnu"** → Reinstalle Python, coche "Add Python to PATH", redemarre le PC

**"Node n'est pas reconnu"** → Reinstalle Node.js, redemarre le PC

**Ecran noir** → Lance build.bat d'abord, puis start.bat

**Chemin OneDrive** → Deplace le projet dans C:\BeatmakerKiller\
