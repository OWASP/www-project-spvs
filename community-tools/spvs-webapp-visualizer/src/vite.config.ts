import { defineConfig } from "vite";
import { svelte } from "@sveltejs/vite-plugin-svelte";

export default defineConfig({
  plugins: [svelte()],
  // Everything that is not the finished page lives under src/, so the
  // tool folder itself holds only spvs-visualizer.html and README.md.
  root: ".",
  // Relative asset URLs so the built app works when opened straight from
  // disk (file://) as well as from any sub-path, which is what lets this
  // tool be double-clicked like the others in community-tools/.
  base: "./",
  build: {
    outDir: "dist",
    emptyOutDir: true,
    target: "es2022",
    assetsInlineLimit: 0,
    // One classic IIFE chunk, not ES modules: build/bundle-single-file.mjs
    // inlines it so the page opens from file://, where a module script is
    // blocked by CORS. Code-splitting is traded away for that; see the
    // comment at the top of that script.
    rollupOptions: {
      output: {
        format: "iife",
        inlineDynamicImports: true,
        entryFileNames: "assets/[name]-[hash].js",
        assetFileNames: "assets/[name]-[hash][extname]",
      },
    },
  },
  test: {
    // jsdom, not node: the .xlsx reader uses DOMParser and
    // DecompressionStream -- the same APIs it uses in the browser -- so
    // the tests exercise the real code path rather than a shim.
    environment: "jsdom",
    include: ["tests/**/*.test.ts"],
  },
});
