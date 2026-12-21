// Produce only the self-contained synthetic teaching exercise. No server surface.
import { build } from "esbuild";
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const file = process.argv[2];
const website = process.argv[3] === "--websites";
if (!file || !file.endsWith(".html")) throw new Error("Specify a new .html output path");
const read = p => readFileSync(resolve(root, p), "utf8");
const style = (path, start, end) => {
  // Multiline selectors must match on Windows checkouts as well as Linux CI.
  const css = read(path).replaceAll("\r\n", "\n");
  const a = css.indexOf(start), b = css.indexOf(end, a + 1);
  if (a < 0 || b < a) throw new Error("Shared stylesheet section unavailable");
  return css.slice(a,b);
};
const bundle = await build({
  stdin: {
    contents: [
      'import { createRoot } from "react-dom/client";',
      website ? 'import EvidenceBoard from "./src/WebsiteStudy";' : 'import EvidenceBoard from "./src/EvidenceBoard";',
      'createRoot(document.querySelector("#root")).render(<EvidenceBoard />);',
      'const t = document.querySelector("#theme");',
      't.onclick = () => { const d = document.documentElement.dataset;',
      'd.theme = d.theme === "light" ? "dark" : "light";',
      't.textContent = d.theme === "light" ? "Dark mode" : "Light mode"; };',
    ].join("\n"),
    resolveDir: root, loader: "tsx",
  },
  format: "iife", bundle: true, minify: true, legalComments: "inline",
  define: {"process.env.NODE_ENV": '"production"'}, jsx: "automatic",
  write: false, outdir: resolve(root, "dist"),
});
const source = ext => bundle.outputFiles.find(f => f.path.endsWith(ext)).text;
const fonts = ["dmsans", "bricolagegrotesque"];
const licensePaths = ["react", "react-dom", "scheduler"].map(n => "node_modules/"+n+"/LICENSE")
  .concat(fonts.map(n => "public/assets/fonts/"+n+"-LICENSE.txt"));
let base = style("src/styles.css", ":root {", "code,\npre {")
  + style("src/deck.css", "@font-face", ".rail {")
  + style("src/theme.css", ":root {", ':root:not([data-theme="blue"]) {');
for (const font of fonts) {
  const path = "/assets/fonts/" + font + ".woff2";
  base = base.replace(path, "data:font/woff2;base64," + readFileSync(resolve(root, "public"+path)).toString("base64"));
}
const css = base + source(".css") + [
  "body{padding:0 clamp(12px,4vw,52px);background:var(--canvas);color:var(--ink)}",
  "nav{max-width:1180px;display:flex;align-items:center;justify-content:space-between;margin:auto;padding:19px 0;border-bottom:1px solid var(--edge)}",
  "nav b{font:700 20px Bricolage,sans-serif;letter-spacing:-.04em}",
  "nav button{color:var(--muted-ink);font-size:13px;min-height:32px}",
].join("");
if (/url\(["']?(?!data:)[a-z/]/i.test(css)) throw new Error("Nonembedded asset");
const page = [
  '<!doctype html><html lang="en" data-theme="light"><head><meta charset="utf-8">',
  '<meta name="viewport" content="width=device-width, initial-scale=1">',
  '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; font-src data:; img-src data:; base-uri \'none\'; form-action \'none\'">',
  "<title>Beyond Task Talk · ", website ? "The website handoff" : "The evidence test", "</title><style>", css, "</style></head><body>",
  '<nav><b>Beyond Task Talk</b><button id="theme">Dark mode</button></nav>',
  '<main id="root"><noscript>Enable JavaScript for the offline exercise.</noscript></main>',
  "<script>", source(".js").replace(/<\/script/gi,"<\\/script"), "</script>",
  '<script type="text/plain" id="licenses">',
  licensePaths.map(read).join("\n").replace(/<\/script/gi,"<\\/script"),
  "</script></body></html>",
].join("\n");
writeFileSync(file, page, {flag:"wx"});
