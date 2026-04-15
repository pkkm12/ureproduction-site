const { app, BrowserWindow, shell, dialog } = require("electron");
const { spawn } = require("child_process");
const path = require("path");
const http = require("http");
const fs = require("fs");

const PORT = 8001;
const isDev = process.argv.includes("--dev");
let pythonProcess = null;
let mainWindow = null;
let loadingWindow = null;

function getPythonCommand() {
  const cmds =
    process.platform === "win32"
      ? ["python", "python3", "py"]
      : ["python3", "python"];
  for (const cmd of cmds) {
    try {
      require("child_process").execSync(`${cmd} --version`, {
        stdio: "ignore",
      });
      return cmd;
    } catch (e) {
      continue;
    }
  }
  return null;
}

function getBackendDir() {
  if (isDev) {
    return path.join(__dirname, "..", "backend");
  }
  return path.join(process.resourcesPath, "backend");
}

function waitForServer() {
  return new Promise((resolve, reject) => {
    let attempts = 0;
    const maxAttempts = 90;
    const check = () => {
      attempts++;
      const req = http.get(`http://localhost:${PORT}/api/`, (res) => {
        if (res.statusCode === 200) {
          resolve();
        } else if (attempts < maxAttempts) {
          setTimeout(check, 1000);
        } else {
          reject(new Error("Le serveur ne repond pas (timeout 90s)"));
        }
      });
      req.on("error", () => {
        if (attempts < maxAttempts) {
          setTimeout(check, 1000);
        } else {
          reject(new Error("Le serveur ne demarre pas (timeout 90s)"));
        }
      });
      req.setTimeout(2000, () => {
        req.destroy();
        if (attempts < maxAttempts) {
          setTimeout(check, 1000);
        }
      });
    };
    check();
  });
}

function startBackend() {
  return new Promise((resolve, reject) => {
    const pythonCmd = getPythonCommand();
    if (!pythonCmd) {
      reject(
        new Error(
          "Python non trouve !\n\nInstalle Python 3.10+ depuis python.org\nCoche 'Add Python to PATH' pendant l'installation."
        )
      );
      return;
    }

    const backendDir = getBackendDir();
    if (!fs.existsSync(path.join(backendDir, "server.py"))) {
      reject(new Error(`server.py introuvable dans:\n${backendDir}`));
      return;
    }

    const env = {
      ...process.env,
      DESKTOP_MODE: "true",
      CORS_ORIGINS: "*",
      TRAP_DATA_DIR: path.join(app.getPath("userData"), "data"),
    };

    // Load .env file
    const envFile = path.join(backendDir, ".env");
    if (fs.existsSync(envFile)) {
      fs.readFileSync(envFile, "utf-8")
        .split("\n")
        .forEach((line) => {
          const trimmed = line.trim();
          if (!trimmed || trimmed.startsWith("#")) return;
          const eqIdx = trimmed.indexOf("=");
          if (eqIdx > 0) {
            env[trimmed.slice(0, eqIdx).trim()] = trimmed.slice(eqIdx + 1).trim();
          }
        });
    }

    console.log(`[Electron] Starting: ${pythonCmd} -m uvicorn server:app --port ${PORT}`);
    console.log(`[Electron] CWD: ${backendDir}`);

    pythonProcess = spawn(
      pythonCmd,
      ["-u", "-m", "uvicorn", "server:app", "--host", "127.0.0.1", "--port", String(PORT)],
      { cwd: backendDir, env, stdio: ["ignore", "pipe", "pipe"] }
    );

    pythonProcess.stdout.on("data", (d) => console.log(`[Backend] ${d.toString().trim()}`));
    pythonProcess.stderr.on("data", (d) => console.log(`[Backend] ${d.toString().trim()}`));
    pythonProcess.on("error", (err) =>
      reject(new Error(`Erreur lancement backend:\n${err.message}`))
    );
    pythonProcess.on("exit", (code) => {
      if (code !== 0 && code !== null) {
        console.error(`[Electron] Backend exit code: ${code}`);
      }
    });

    // Wait for server to respond
    waitForServer().then(resolve).catch(reject);
  });
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1024,
    minHeight: 700,
    title: "Trap Studio Pro",
    icon: path.join(__dirname, "icon.png"),
    backgroundColor: "#09090B",
    show: false, // Don't show until ready
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
    autoHideMenuBar: true,
  });

  mainWindow.loadURL(`http://localhost:${PORT}`);

  // Show window only when content is fully loaded
  mainWindow.webContents.on("did-finish-load", () => {
    // Close loading window if still open
    if (loadingWindow && !loadingWindow.isDestroyed()) {
      loadingWindow.close();
      loadingWindow = null;
    }
    mainWindow.show();
    mainWindow.focus();
  });

  // Fallback: show after 8 seconds even if did-finish-load hasn't fired
  setTimeout(() => {
    if (mainWindow && !mainWindow.isDestroyed() && !mainWindow.isVisible()) {
      if (loadingWindow && !loadingWindow.isDestroyed()) {
        loadingWindow.close();
        loadingWindow = null;
      }
      mainWindow.show();
      mainWindow.focus();
    }
  }, 8000);

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: "deny" };
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

function createLoadingWindow() {
  const win = new BrowserWindow({
    width: 420,
    height: 280,
    frame: false,
    resizable: false,
    backgroundColor: "#09090B",
    alwaysOnTop: true,
    webPreferences: { contextIsolation: true, nodeIntegration: false },
  });

  const html = `<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
body{margin:0;background:#09090B;color:#fff;font-family:'Segoe UI',monospace;display:flex;flex-direction:column;align-items:center;justify-content:center;height:100vh;-webkit-app-region:drag}
.logo{width:56px;height:56px;background:#F94144;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:26px;margin-bottom:14px}
h1{font-size:16px;letter-spacing:3px;margin:0 0 6px;font-weight:700}
p{font-size:10px;color:#8A8A93;letter-spacing:2px;margin:0 0 20px}
.bar{width:180px;height:3px;background:#27272A;border-radius:2px;overflow:hidden}
.fill{height:100%;background:#F94144;border-radius:2px;animation:slide 1.2s ease-in-out infinite}
@keyframes slide{0%{width:5%;margin-left:0}50%{width:35%;margin-left:40%}100%{width:5%;margin-left:95%}}
</style></head><body>
<div class="logo">&#9889;</div>
<h1>TRAP STUDIO PRO</h1>
<p>DEMARRAGE DU MOTEUR...</p>
<div class="bar"><div class="fill"></div></div>
</body></html>`;

  win.loadURL(`data:text/html;charset=utf-8,${encodeURIComponent(html)}`);
  return win;
}

app.whenReady().then(async () => {
  loadingWindow = createLoadingWindow();

  try {
    await startBackend();
    console.log("[Electron] Backend ready, opening main window...");
    createWindow();
  } catch (err) {
    console.error("[Electron] Startup error:", err.message);
    if (loadingWindow && !loadingWindow.isDestroyed()) {
      loadingWindow.close();
    }
    dialog.showErrorBox(
      "Trap Studio Pro - Erreur",
      `${err.message}\n\nSolutions :\n1. Verifiez que Python 3.10+ est installe\n2. Ouvrez un terminal et lancez :\n   cd backend\n   pip install -r requirements-desktop.txt\n3. Relancez l'application`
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
