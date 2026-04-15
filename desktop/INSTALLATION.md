# TRAP STUDIO PRO - Guide d'Installation Desktop

## Ce dont tu as besoin

Avant de commencer, installe ces 2 programmes (gratuits) :

### 1. Python (le moteur audio)
- Va sur : **https://www.python.org/downloads/**
- Clique sur le gros bouton jaune "Download Python 3.x.x"
- Lance l'installateur
- **TRES IMPORTANT** : Coche la case **"Add Python to PATH"** en bas de la fenetre !
- Clique "Install Now"

### 2. Node.js (pour construire l'interface)
- Va sur : **https://nodejs.org/**
- Telecharge la version **LTS** (bouton de gauche)
- Lance l'installateur, clique "Next" partout

---

## Installation en 3 etapes

### Etape 1 : Telecharge le projet

**Option A** - Depuis GitHub (si le projet est sur GitHub) :
```
git clone https://github.com/TON-USER/trap-studio-pro.git
cd trap-studio-pro
```

**Option B** - Depuis un fichier ZIP :
- Telecharge le ZIP
- Dezippe-le sur ton Bureau
- Ouvre le dossier

### Etape 2 : (Optionnel) Ajoute ta cle OpenAI

Pour les compositions IA (melodies generees par intelligence artificielle) :
1. Va sur **https://platform.openai.com/api-keys** et cree une cle API
2. Ouvre le fichier `backend/.env` avec le Bloc-notes
3. Ajoute cette ligne :
```
OPENAI_API_KEY=sk-ta_cle_openai_ici
```
> Sans cette cle, l'app fonctionne quand meme mais utilise des compositions aleatoires au lieu de l'IA.

### Etape 3 : Construis l'application

1. Ouvre le dossier `desktop` du projet
2. **Double-clique sur `build.bat`**
3. Attends que tout s'installe (5-10 minutes la premiere fois)
4. A la fin, le dossier `dist` s'ouvre avec l'installateur

---

## Lancement rapide (sans installer)

Si tu veux juste lancer l'app sans creer d'installateur :
1. Ouvre le dossier `desktop`
2. **Double-clique sur `start-dev.bat`**
3. L'application se lance directement

---

## Installer le .exe

Apres le build :
1. Va dans le dossier `desktop/dist/`
2. Double-clique sur **"Trap Studio Pro Setup 4.0.0.exe"**
3. Suis les instructions (choisis ou installer, clique "Installer")
4. Un raccourci apparait sur ton Bureau !

---

## Utilisation

1. **Lance** Trap Studio Pro depuis le raccourci Bureau
2. **Importe** tes sons WAV (kick, snare, hi-hat, 808...)
3. **Configure** BPM, tonalite, style
4. **Genere** un beat ou utilise x3 pour 3 variations
5. **Ameliore** avec l'IA ou regenere des parties
6. **Exporte** le master WAV, les stems, ou le MIDI pour FL Studio

---

## FAQ / Problemes courants

### "Python n'est pas reconnu"
- Reinstalle Python et coche **"Add Python to PATH"**
- Redemarre ton PC apres l'installation

### "Node n'est pas reconnu"  
- Reinstalle Node.js depuis nodejs.org
- Redemarre ton PC

### "L'application ne se lance pas"
- Ouvre un terminal (cmd) dans le dossier `backend`
- Tape : `pip install -r requirements.txt`
- Verifie que ca s'installe sans erreur

### "Les compositions IA ne fonctionnent pas"
- C'est normal si tu n'as pas de cle OPENAI_API_KEY
- L'app utilise des compositions aleatoires a la place
- Pour l'IA : ajoute ta cle dans `backend/.env` (voir Etape 2)

### "Ou sont mes donnees ?"
- Tes beats sont sauvegardes dans : `C:\Users\TON_NOM\.trapstudiopro\`
- Tes samples importes sont dans le dossier temporaire de l'app

---

## Structure du projet

```
trap-studio-pro/
├── backend/          ← Moteur audio Python
│   ├── server.py     ← Serveur API
│   ├── audio_engine.py ← Generateur de beats
│   ├── file_db.py    ← Base de donnees locale
│   └── static/       ← Frontend compile (cree au build)
├── frontend/         ← Interface React
├── desktop/          ← Projet Electron
│   ├── main.js       ← Application desktop
│   ├── build.bat     ← Script de build
│   ├── start-dev.bat ← Lancement rapide
│   └── dist/         ← Installateur (cree au build)
```

---

**Trap Studio Pro v4.0** - AI Beatmaker Engine
