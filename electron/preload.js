// preload can expose safe APIs if needed
const { contextBridge } = require('electron');

contextBridge.exposeInMainWorld('electron', {
  env: {
    START_URL: process.env.START_URL || ''
  }
});
