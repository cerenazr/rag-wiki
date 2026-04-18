import { defineConfig } from "tsup";

export default defineConfig([
  {
    entry: { index: "src/index.ts" },
    format: ["esm", "cjs"],
    dts: true,
    clean: true,
    external: ["react", "react-dom"],
  },
  {
    entry: { react: "src/react/index.tsx" },
    format: ["esm", "cjs"],
    dts: true,
    external: ["react", "react-dom"],
  },
]);
