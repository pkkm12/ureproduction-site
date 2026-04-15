const { app, BrowserWindow, shell, dialog } = require("electron");
const { spawn, execSync } = require("child_process");
const path = require("path");
const http = require("http");
const fs = require("fs");

const PORT = 8001;
const isDev = process.argv.includes("--dev");
let pythonProcess = null;
let mainWindow = null;

// ── Logging ──
function log(msg) {
  const ts = new Date().toLocaleTimeString();
  console.log(`[${ts}] ${msg}`);
}

// ── Python detection ──
function getPythonCommand() {
  const cmds =
    process.platform === "win32"
      ? ["python", "py", "python3"]
      : ["python3", "python"];
  for (const cmd of cmds) {
    try {
      const ver = execSync(`${cmd} --version`, { encoding: "utf-8" }).trim();
      log(`Found: ${ver} (${cmd})`);
      return cmd;
    } catch (e) {
      continue;
    }
  }
  return null;
}

// ── Backend directory ──
function getBackendDir() {
  if (isDev) {
    return path.join(__dirname, "..", "backend");
  }
  return path.join(process.resourcesPath, "backend");
}

// ── Check if frontend build exists ──
function checkFrontendBuild() {
  const backendDir = getBackendDir();
  const staticDir = path.join(backendDir, "static");
  const indexFile = path.join(staticDir, "index.html");
  if (fs.existsSync(indexFile)) {
    log(`Frontend build found: ${indexFile}`);
    return true;
  }
  log(`WARNING: No frontend build at ${staticDir}`);
  return false;
}

// ── Wait for backend to respond ──
function waitForServer() {
  return new Promise((resolve, reject) => {
    let attempts = 0;
    const maxAttempts = 60;
    const check = () => {
      attempts++;
      if (attempts > maxAttempts) {
        reject(new Error("Le serveur ne demarre pas (timeout 60s)"));
        return;
      }
      const req = http.get(`http://127.0.0.1:${PORT}/api/`, (res) => {
        let body = "";
        res.on("data", (d) => (body += d));
        res.on("end", () => {
          log(`Server responded: ${res.statusCode} (attempt ${attempts})`);
          resolve();
        });
      });
      req.on("error", () => setTimeout(check, 1000));
      req.setTimeout(2000, () => {
        req.destroy();
        setTimeout(check, 1000);
      });
    };
    check();
  });
}

// ── Start Python backend ──
function startBackend() {
  return new Promise((resolve, reject) => {
    const pythonCmd = getPythonCommand();
    if (!pythonCmd) {
      reject(
        new Error(
          "Python non trouve !\n\n" +
            "1. Telecharge Python depuis: https://www.python.org/downloads/\n" +
            "2. IMPORTANT: Coche 'Add Python to PATH'\n" +
            "3. Redemarre ton PC\n" +
            "4. Relance Trap Studio Pro"
        )
      );
      return;
    }

    const backendDir = getBackendDir();
    const serverPy = path.join(backendDir, "server.py");
    if (!fs.existsSync(serverPy)) {
      reject(new Error(`Fichier introuvable:\n${serverPy}`));
      return;
    }

    // Environment
    const env = {
      ...process.env,
      DESKTOP_MODE: "true",
      CORS_ORIGINS: "*",
      TRAP_DATA_DIR: path.join(app.getPath("userData"), "data"),
    };

    // Load .env
    const envFile = path.join(backendDir, ".env");
    if (fs.existsSync(envFile)) {
      fs.readFileSync(envFile, "utf-8")
        .split("\n")
        .forEach((line) => {
          const t = line.trim();
          if (!t || t.startsWith("#")) return;
          const i = t.indexOf("=");
          if (i > 0) env[t.slice(0, i).trim()] = t.slice(i + 1).trim();
        });
    }

    log(`Backend dir: ${backendDir}`);
    log(`Starting: ${pythonCmd} -m uvicorn server:app --port ${PORT}`);

    pythonProcess = spawn(
      pythonCmd,
      [
        "-u",
        "-m",
        "uvicorn",
        "server:app",
        "--host",
        "127.0.0.1",
        "--port",
        String(PORT),
      ],
      { cwd: backendDir, env, stdio: ["ignore", "pipe", "pipe"] }
    );

    pythonProcess.stdout.on("data", (d) => log(`[py] ${d.toString().trim()}`));
    pythonProcess.stderr.on("data", (d) => log(`[py] ${d.toString().trim()}`));
    pythonProcess.on("error", (err) =>
      reject(new Error(`Backend error: ${err.message}`))
    );
    pythonProcess.on("exit", (code) => {
      if (code !== 0 && code !== null) {
        log(`Backend crashed with code ${code}`);
      }
    });

    waitForServer().then(resolve).catch(reject);
  });
}

// ── Diagnostic HTML (shown when frontend build is missing) ──
function getDiagnosticHTML() {
  const backendDir = getBackendDir();
  return `<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Trap Studio Pro</title>
<style>
  body{margin:0;background:#09090B;color:#fff;font-family:'Segoe UI',Arial,sans-serif;display:flex;align-items:center;justify-content:center;min-height:100vh}
  .box{max-width:520px;padding:40px;text-align:center}
  .logo{width:64px;height:64px;background:#F94144;border-radius:10px;display:inline-flex;align-items:center;justify-content:center;font-size:32px;margin-bottom:20px}
  h1{font-size:22px;letter-spacing:2px;margin:0 0 8px}
  .sub{font-size:12px;color:#8A8A93;margin:0 0 24px;letter-spacing:1px}
  .msg{background:#1a1a1e;border:1px solid #27272A;border-radius:8px;padding:20px;text-align:left;margin:16px 0}
  .msg h2{font-size:14px;color:#F94144;margin:0 0 12px}
  .msg p{font-size:12px;color:#ccc;line-height:1.7;margin:4px 0}
  .cmd{background:#09090B;border:1px solid #27272A;border-radius:4px;padding:8px 12px;font-family:'Consolas',monospace;font-size:11px;color:#10B981;margin:6px 0;display:block;text-align:left}
  .ok{color:#10B981;font-size:13px;margin-top:20px}
  .path{font-size:10px;color:#555;word-break:break-all;margin-top:16px}
</style></head><body>
<div class="box">
  <div class="logo">&#9889;</div>
  <h1>TRAP STUDIO PRO</h1>
  <p class="sub">MOTEUR AUDIO OK - INTERFACE NON COMPILEE</p>
  <div class="msg">
    <h2>Le backend fonctionne, mais le frontend n'est pas compile.</h2>
    <p>Ouvre un terminal (cmd) et lance ces commandes :</p>
    <code class="cmd">cd frontend</code>
    <code class="cmd">npm install</code>
    <code class="cmd">set REACT_APP_BACKEND_URL=http://localhost:8001</code>
    <code class="cmd">npm run build</code>
    <p>Puis copie le contenu :</p>
    <code class="cmd">xcopy /s /e /y build\\* ..\\backend\\static\\</code>
    <p>Ou utilise simplement :</p>
    <code class="cmd">cd desktop</code>
    <code class="cmd">build.bat</code>
  </div>
  <p class="ok">Le serveur API repond sur http://localhost:${PORT}/api/</p>
  <p class="path">Backend: ${backendDir}</p>
</div>
</body></html>`;
}

// ── Main window ──
function createWindow() {
  const hasBuild = checkFrontendBuild();

  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1024,
    minHeight: 700,
    title: "Trap Studio Pro",
    icon: path.join(__dirname, "icon.png"),
    backgroundColor: "#09090B",
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
    autoHideMenuBar: true,
  });

  // ── Error & debug logging ──
  mainWindow.webContents.on("did-fail-load", (e, code, desc, url) => {
    log(`LOAD FAILED: ${code} ${desc} at ${url}`);
    // Show diagnostic page on load failure
    mainWindow.loadURL(
      `data:text/html;charset=utf-8,${encodeURIComponent(getDiagnosticHTML())}`
    );
  });

  mainWindow.webContents.on("console-message", (e, level, msg) => {
    if (level >= 2) log(`[renderer] ${msg}`);
  });

  mainWindow.webContents.on(
    "render-process-gone",
    (e, details) => {
      log(`Renderer crashed: ${details.reason}`);
    }
  );

  // ── Show window when page loads ──
  mainWindow.webContents.on("did-finish-load", () => {
    log("did-finish-load fired");
    if (!mainWindow.isVisible()) {
      mainWindow.show();
      mainWindow.focus();
    }
  });

  // ── Fallback: always show after 5s ──
  setTimeout(() => {
    if (mainWindow && !mainWindow.isDestroyed() && !mainWindow.isVisible()) {
      log("Fallback show after 5s");
      mainWindow.show();
      mainWindow.focus();
    }
  }, 5000);

  // ── DevTools in dev mode ──
  if (isDev) {
    mainWindow.webContents.openDevTools({ mode: "bottom" });
  }

  // ── Load the page ──
  if (hasBuild) {
    const url = `http://127.0.0.1:${PORT}`;
    log(`Loading frontend: ${url}`);
    mainWindow.loadURL(url);
  } else {
    log("No build found, showing diagnostic page");
    mainWindow.loadURL(
      `data:text/html;charset=utf-8,${encodeURIComponent(getDiagnosticHTML())}`
    );
  }

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: "deny" };
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

// ── App lifecycle ──
app.whenReady().then(async () => {
  log("Trap Studio Pro starting...");

  try {
    await startBackend();
    log("Backend ready!");
    createWindow();
  } catch (err) {
    log(`STARTUP ERROR: ${err.message}`);
    dialog.showErrorBox(
      "Trap Studio Pro - Erreur",
      `${err.message}\n\n` +
        `Solutions :\n` +
        `1. Verifiez que Python 3.10+ est installe\n` +
        `2. Ouvrez un terminal :\n` +
        `   cd backend\n` +
        `   pip install -r requirements-desktop.txt\n` +
        `3. Relancez l'application`
    );
    app.quit();
  }
});

app.on("window-all-closed", () => {
  if (pythonProcess) {
    pythonProcess.kill();
    pythonProcess = null;
  }
  app.quit();
});

app.on("before-quit", () => {
  if (pythonProcess) {
    pythonProcess.kill();
    pythonProcess = null;
  }
});
