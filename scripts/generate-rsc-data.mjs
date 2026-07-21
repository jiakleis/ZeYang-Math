import { writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const distDir = join(process.cwd(), "dist", "server");

const routes = [
  "/",
  "/practice",
  "/quiz",
  "/result",
  "/data",
  "/errors",
  "/weak",
  "/settings",
  "/ai-admin",
];

async function main() {
  // Import the main server directly (uses file:// URL for Windows compat)
  const serverPath = pathToFileURL(join(distDir, "index.js")).href;
  const serverModule = await import(serverPath);
  const handler = serverModule.default;

  const outDir = join(distDir, "rsc-data");
  mkdirSync(outDir, { recursive: true });

  for (const route of routes) {
    // Vinext RSC detection uses .rsc suffix, not headers
    const rscPath = route === "/" ? "/.rsc" : `${route}.rsc`;
    const url = `http://localhost${rscPath}`;
    const request = new Request(url);

    try {
      const response = await handler.fetch(request);
      if (!response.ok) {
        console.error(`  [FAIL] ${route}: status ${response.status}`);
        continue;
      }
      const text = await response.text();
      if (!text) {
        console.error(`  [FAIL] ${route}: empty response`);
        continue;
      }

      // Pass the entire RSC response as a single chunk (newlines are part of the format)
      const chunks = [text];

      const fileName = route === "/" ? "_index.json" : `${route.replace(/\//g, "_")}.json`;
      const filePath = join(outDir, fileName);
      writeFileSync(filePath, JSON.stringify(chunks), "utf-8");
      console.log(`  [OK] ${route}: ${chunks.length} chunks, ${text.length} bytes`);
    } catch (err) {
      console.error(`  [FAIL] ${route}: ${err.message}`);
    }
  }
}

main().catch((err) => {
  console.error("Fatal error:", err);
  process.exit(1);
});