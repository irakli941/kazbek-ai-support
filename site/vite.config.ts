import { defineConfig } from "vitest/config";

export default defineConfig({
  // Relative, so the built page works from any folder of a free static host.
  base: "./",
  // The logo is read from the shop's own folder (ADR 0008). Nothing else outside site/ is served:
  // the other parts keep visitors' chats and a key in their folders.
  server: {
    fs: { allow: [".", "../store/brand"] },
    port: 5183,
    strictPort: true,
    // The page asks the chatbot under its own address; the chatbot stays as it is (ADR 0008).
    proxy: {
      "/api/agent": {
        target: "http://127.0.0.1:8320",
        changeOrigin: true,
        rewrite: (path) => path.replace("/api/agent", "/api"),
        configure: (proxy) => {
          proxy.on("error", (_error, _request, reply) => {
            if ("writeHead" in reply && !reply.headersSent) {
              reply.writeHead(502).end();
            }
          });
        },
      },
      "/api/chatbot": {
        target: "http://127.0.0.1:8310",
        changeOrigin: true,
        rewrite: (path) => path.replace("/api/chatbot", "/api"),
        // A stopped chatbot is a bad gateway, as a host would say it, so the page can tell.
        configure: (proxy) => {
          proxy.on("error", (_error, _request, reply) => {
            if ("writeHead" in reply && !reply.headersSent) {
              reply.writeHead(502).end();
            }
          });
        },
      },
    },
  },
  build: { target: "es2023", chunkSizeWarningLimit: 900 },
  test: { include: ["tests/**/*.test.ts"] },
});
