const { contextBridge } = require("electron");

contextBridge.exposeInMainWorld("trapStudio", {
  isDesktop: true,
  version: "4.0.0",
});
