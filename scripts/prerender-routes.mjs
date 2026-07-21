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
  const serverPath = pathToFileURL(join(distDir, "index.js")).href;
  const serverModule = await import(serverPath);
  const handler = serverModule.default;

  const outDir = join(distDir, "prerendered-routes");
  mkdirSync(outDir, { recursive: true });

  for (const route of routes) {
    const url = `http://localhost${route}`;
    const request = new Request(url, {
      headers: { "Accept": "text/html" },
    });

    try {
      const response = await handler.fetch(request);
      if (!response.ok) {
        console.error(`  [FAIL] ${route}: status ${response.status}`);
        continue;
      }
      const html = await response.text();
      if (!html) {
        console.error(`  [FAIL] ${route}: empty response`);
        continue;
      }

      const fileName = route === "/" ? "index.html" : `${route.slice(1)}.html`;
      const filePath = join(outDir, fileName);
      writeFileSync(filePath, html, "utf-8");
      console.log(`  [OK] ${route}: ${html.length} bytes -> ${fileName}`);
    } catch (err) {
      console.error(`  [FAIL] ${route}: ${err.message}`);
    }
  }
}

main().catch((err) => {
  console.error("Fatal error:", err);
  process.exit(1);
});
