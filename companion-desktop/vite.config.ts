import { defineConfig } from "vite";
import { resolve } from "node:path";

export default defineConfig({
  base: "./",
  clearScreen: false,
  publicDir: resolve(__dirname, "../assets/companion/models"),
  server: { port: 1420, strictPort: true, fs: { allow: [".."] } },
  build: {
    target: "es2022",
    chunkSizeWarningLimit: 900,
    rollupOptions: {
      input: {
        pet: resolve(__dirname, "index.html"),
        panel: resolve(__dirname, "panel.html"),
        preview: resolve(__dirname, "preview.html"),
      },
    },
  },
});
