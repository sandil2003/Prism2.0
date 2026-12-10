import path from "node:path";
import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vitest/config";

const frontendAnchor = path.resolve(__dirname, "package.json");
const rootTestDir = path.resolve(__dirname, "../test/frontend");

/** Resolve bare npm specifiers imported from ../test/frontend/ against frontend/node_modules. */
const resolveRootTestDeps: Plugin = {
  name: "resolve-root-test-deps",
  async resolveId(source, importer, options) {
    if (!importer || source.startsWith(".") || source.startsWith("/") || source.startsWith("@/") || source.startsWith("\0")) {
      return null;
    }
    const normalizedImporter = path.resolve(importer);
    if (!normalizedImporter.startsWith(rootTestDir)) {
      return null;
    }
    return this.resolve(source, frontendAnchor, { ...options, skipSelf: true });
  },
};

export default defineConfig({
  plugins: [resolveRootTestDeps, react()],
  server: {
    fs: {
      allow: [path.resolve(__dirname, "..")],
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: [path.resolve(rootTestDir, "setup.ts")],
    include: ["../test/frontend/**/*.test.{ts,tsx}"],
    exclude: ["node_modules/**", ".next/**"],
  },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "."),
    },
  },
});
