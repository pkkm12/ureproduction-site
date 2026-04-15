# TRAP STUDIO PRO - Installation Desktop

## Prerequis

Installe ces 2 programmes gratuits :

### Python
1. Va sur **https://www.python.org/downloads/**
2. Clique le bouton jaune "Download"
3. Lance l'installateur
4. **COCHE "Add Python to PATH"** (en bas de la fenetre)
5. Clique "Install Now"

### Node.js
1. Va sur **https://nodejs.org/**
2. Telecharge la version **LTS** (bouton de gauche)
3. Installe en cliquant "Next" partout

---

## Utilisation

### Etape 1 : Telecharge le projet depuis GitHub
Dezippe-le sur ton Bureau ou dans un dossier simple (evite OneDrive).

### Etape 2 : Build (une seule fois)
1. Ouvre le dossier `desktop`
2. **Double-clique sur `build.bat`**
3. Attends la fin (3-5 minutes)

### Etape 3 : Lancer l'application
1. **Double-clique sur `start.bat`** dans le dossier `desktop`
2. Ton navigateur s'ouvre automatiquement sur Trap Studio Pro
3. Pour arreter : ferme la fenetre noire du terminal

---

## Optionnel : Mode Electron (fenetre separee)
Si tu preferes une fenetre dediee au lieu du navigateur :
1. Double-clique sur `start-dev.bat` (installe Electron la premiere fois)

## Optionnel : Compositions IA
1. Va sur **https://platform.openai.com/api-keys**
2. Cree une cle API
3. Ouvre `backend/.env` avec le Bloc-notes
4. Ajoute : `OPENAI_API_KEY=sk-ta-cle-ici`

Sans cle, l'app fonctionne avec des compositions aleatoires.

---

## Problemes courants

**"Python n'est pas reconnu"**
→ Reinstalle Python, coche "Add Python to PATH", redemarre le PC

**"Node n'est pas reconnu"**
→ Reinstalle Node.js, redemarre le PC

**Le build echoue**
→ Ouvre un terminal dans le dossier du projet et tape :
```
cd frontend
npm install --legacy-peer-deps
npx craco build
```

**Erreur OneDrive / chemin trop long**
→ Deplace le projet dans `C:\TrapStudioPro\` (chemin court, pas dans OneDrive)

---

## Fichiers

```
desktop/
  build.bat        ← Build (lance 1 fois)
  start.bat        ← Lancer l'app (navigateur)
  start-dev.bat    ← Lancer en mode Electron
  build-frontend.js ← Script de build automatique
```
