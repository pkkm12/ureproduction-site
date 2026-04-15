const { app, BrowserWindow, shell, dialog } = require("electron");
const { spawn } = require("child_process");
const path = require("path");
const http = require("http");
const fs = require("fs");

const PORT = 8001;
const isDev = process.argv.includes("--dev");
let pythonProcess = null;
let mainWindow = null;

function getPythonCommand() {
  // Try python then python3
  const cmds = process.platform === "win32" ? ["python", "python3"] : ["python3", "python"];
  for (const cmd of cmds) {
    try {
      require("child_process").execSync(`${cmd} --version`, { stdio: "ignore" });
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
  // In production, backend is in resources/backend
  return path.join(process.resourcesPath, "backend");
}

function startBackend() {
  return new Promise((resolve, reject) => {
    const pythonCmd = getPythonCommand();
    if (!pythonCmd) {
      reject(new Error("Python non trouve. Installez Python 3.10+ depuis python.org"));
      return;
    }

    const backendDir = getBackendDir();
    const serverPath = path.join(backendDir, "server.py");

    if (!fs.existsSync(serverPath)) {
      reject(new Error(`server.py non trouve dans: ${backendDir}`));
      return;
    }

    const env = {
      ...process.env,
      DESKTOP_MODE: "true",
      CORS_ORIGINS: "*",
      TRAP_DATA_DIR: path.join(app.getPath("userData"), "data"),
    };

    // Check for .env LLM key
    const envFile = path.join(backendDir, ".env");
    if (fs.existsSync(envFile)) {
      const envContent = fs.readFileSync(envFile, "utf-8");
      envContent.split("\n").forEach((line) => {
        const [key, ...vals] = line.split("=");
        if (key && vals.length > 0) {
          env[key.trim()] = vals.join("=").trim();
        }
      });
    }

    console.log(`Starting backend: ${pythonCmd} -u ${serverPath}`);
    pythonProcess = spawn(
      pythonCmd,
      ["-u", "-m", "uvicorn", "server:app", "--host", "0.0.0.0", "--port", String(PORT)],
      {
        cwd: backendDir,
        env,
        stdio: ["ignore", "pipe", "pipe"],
      }
    );

    pythonProcess.stdout.on("data", (data) => {
      console.log(`[Backend] ${data.toString().trim()}`);
    });
    pythonProcess.stderr.on("data", (data) => {
      const msg = data.toString().trim();
      console.log(`[Backend] ${msg}`);
      if (msg.includes("Application startup complete")) {
        resolve();
      }
    });
    pythonProcess.on("error", (err) => {
      reject(new Error(`Erreur demarrage backend: ${err.message}`));
    });
    pythonProcess.on("exit", (code) => {
      if (code !== 0 && code !== null) {
        console.error(`Backend exit code: ${code}`);
      }
    });

    // Timeout fallback: poll the server
    let attempts = 0;
    const maxAttempts = 60;
    const checkInterval = setInterval(() => {
      attempts++;
      http
        .get(`http://localhost:${PORT}/api/`, (res) => {
          if (res.statusCode === 200) {
            clearInterval(checkInterval);
            resolve();
          }
        })
        .on("error", () => {
          if (attempts >= maxAttempts) {
            clearInterval(checkInterval);
            reject(new Error("Backend ne demarre pas apres 60s"));
          }
        });
    }, 1000);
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
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
    autoHideMenuBar: true,
  });

  mainWindow.loadURL(`http://localhost:${PORT}`);

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: "deny" };
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

function createLoadingWindow() {
  const loading = new BrowserWindow({
    width: 420,
    height: 280,
    frame: false,
    transparent: false,
    resizable: false,
    backgroundColor: "#09090B",
    webPreferences: { contextIsolation: true, nodeIntegration: false },
  });

  loading.loadURL(
    `data:text/html;charset=utf-8,${encodeURIComponent(`
    <!DOCTYPE html>
    <html><head><style>
      body{margin:0;background:#09090B;color:#fff;font-family:monospace;display:flex;flex-direction:column;align-items:center;justify-content:center;height:100vh}
      .logo{width:60px;height:60px;background:#F94144;border-radius:6px;display:flex;align-items:center;justify-content:center;font-size:28px;margin-bottom:16px}
      h1{font-size:18px;letter-spacing:4px;margin:0 0 8px}
      p{font-size:11px;color:#8A8A93;letter-spacing:2px;margin:0 0 24px}
      .bar{width:200px;height:3px;background:#27272A;border-radius:2px;overflow:hidden}
      .fill{width:30%;height:100%;background:#F94144;border-radius:2px;animation:load 1.5s ease-in-out infinite}
      @keyframes load{0%{width:10%;margin-left:0}50%{width:40%;margin-left:30%}100%{width:10%;margin-left:90%}}
    </style></head><body>
      <div class="logo">&#9889;</div>
      <h1>TRAP STUDIO PRO</h1>
      <p>CHARGEMENT...</p>
      <div class="bar"><div class="fill"></div></div>
    </body></html>
  `)}`
  );

  return loading;
}

app.whenReady().then(async () => {
  const loading = createLoadingWindow();

  try {
    await startBackend();
    loading.close();
    createWindow();
  } catch (err) {
    loading.close();
    dialog.showErrorBox(
      "Trap Studio Pro - Erreur",
      `${err.message}\n\nVerifiez que Python 3.10+ est installe et que les dependances sont installees.\n\nLancez: pip install -r requirements.txt`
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
