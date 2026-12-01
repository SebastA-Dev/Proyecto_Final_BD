import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

const target = process.env.VITE_API_TARGET || "http://localhost:8080";

const servicePrefixes = [
  "/identidad",
  "/infraestructura",
  "/catalogo",
  "/terceros",
  "/transporte",
  "/compras",
  "/inventarios",
  "/ventas",
  "/reportes",
];

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: Object.fromEntries(
      servicePrefixes.map((prefix) => [
        prefix,
        {
          target,
          changeOrigin: true,
        },
      ])
    ),
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/testSetup.ts",
  },
});
