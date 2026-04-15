/**
 * build-frontend.js
 * Prepares and builds the React frontend for desktop mode.
 * Removes private Emergent dependencies, fixes conflicts, builds clean.
 * 
 * Usage: node build-frontend.js
 */
const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

const FRONTEND_DIR = path.join(__dirname, "..", "frontend");
const BACKEND_DIR = path.join(__dirname, "..", "backend");
const STATIC_DIR = path.join(BACKEND_DIR, "static");

function log(msg) {
  console.log(`  [build] ${msg}`);
}

function run(cmd, cwd) {
  log(`> ${cmd}`);
  execSync(cmd, { cwd, stdio: "inherit", env: { ...process.env, REACT_APP_BACKEND_URL: "" } });
}

// ── Step 1: Clean package.json (remove private deps) ──
log("Preparing package.json...");
const pkgPath = path.join(FRONTEND_DIR, "package.json");
const pkgBackup = path.join(FRONTEND_DIR, "package.json.backup");
const pkg = JSON.parse(fs.readFileSync(pkgPath, "utf-8"));

// Backup original
fs.copyFileSync(pkgPath, pkgBackup);

// Remove private Emergent packages from devDependencies
const privatePackages = ["@emergentbase/visual-edits"];
let removed = [];
if (pkg.devDependencies) {
  for (const p of privatePackages) {
    if (pkg.devDependencies[p]) {
      delete pkg.devDependencies[p];
      removed.push(p);
    }
  }
}
if (removed.length > 0) {
  log(`Removed private deps: ${removed.join(", ")}`);
}

// Write cleaned package.json
fs.writeFileSync(pkgPath, JSON.stringify(pkg, null, 2));

// ── Step 2: Minimal craco config (just the @ alias) ──
log("Writing minimal craco config...");
const cracoPath = path.join(FRONTEND_DIR, "craco.config.js");
const cracoBackup = path.join(FRONTEND_DIR, "craco.config.js.backup");
fs.copyFileSync(cracoPath, cracoBackup);

const minimalCraco = `
const path = require("path");
module.exports = {
  webpack: {
    alias: { '@': path.resolve(__dirname, 'src') },
  },
};
`;
fs.writeFileSync(cracoPath, minimalCraco);

// ── Step 3: npm install ──
log("Installing dependencies (this may take a few minutes)...");
try {
  // Try normal install first
  run("npm install --legacy-peer-deps", FRONTEND_DIR);
} catch (e) {
  log("Retrying with --force...");
  run("npm install --force", FRONTEND_DIR);
}

// ── Step 4: Build ──
log("Building React frontend...");
try {
  run("npx craco build", FRONTEND_DIR);
} catch (e) {
  log("craco build failed, trying react-scripts...");
  run("npx react-scripts build", FRONTEND_DIR);
}

// ── Step 5: Copy build to backend/static ──
log("Copying build to backend/static...");
if (fs.existsSync(STATIC_DIR)) {
  fs.rmSync(STATIC_DIR, { recursive: true, force: true });
}

function copyDir(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const srcPath = path.join(src, entry.name);
    const destPath = path.join(dest, entry.name);
    if (entry.isDirectory()) {
      copyDir(srcPath, destPath);
    } else {
      fs.copyFileSync(srcPath, destPath);
    }
  }
}

const buildDir = path.join(FRONTEND_DIR, "build");
if (fs.existsSync(buildDir)) {
  copyDir(buildDir, STATIC_DIR);
  log(`Copied to ${STATIC_DIR}`);
} else {
  log("ERROR: build/ directory not found!");
  process.exit(1);
}

// ── Step 6: Restore original files ──
log("Restoring original config files...");
if (fs.existsSync(pkgBackup)) {
  fs.copyFileSync(pkgBackup, pkgPath);
  fs.unlinkSync(pkgBackup);
}
if (fs.existsSync(cracoBackup)) {
  fs.copyFileSync(cracoBackup, cracoPath);
  fs.unlinkSync(cracoBackup);
}

log("");
log("Frontend build complete!");
log(`Files in: ${STATIC_DIR}`);
