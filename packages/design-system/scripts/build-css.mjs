// Emits dist/carbon.css with Carbon's prebuilt stylesheet INLINED, replacing the
// bare `@import "@carbon/styles/css/styles.css"`.
//
// Why inline instead of ship the @import: the consumer is Reflex, which feeds
// carbon.css through its frontend bundler (bun) at `reflex export`. A bare
// specifier @import needs the bundler to node-resolve @carbon/styles from
// `.web/node_modules` — but that transitive CSS dep isn't hoisted there, so the
// bundler throws `ENOENT … @carbon/styles/css/styles.css` and no frontend builds.
// Inlining makes dist/carbon.css fully self-contained: identical in dev and prod,
// zero runtime resolution. Carbon's styles.css has no @import/@layer and only
// absolute-URL font refs, so inlining is byte-for-byte equivalent to the import.
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const pkgRoot = dirname(dirname(fileURLToPath(import.meta.url))); // scripts/ -> package root

const IMPORT = '@import "@carbon/styles/css/styles.css" layer(components);';

let carbon = readFileSync(require.resolve("@carbon/styles/css/styles.css"), "utf8");
// @charset must lead a stylesheet and is illegal nested inside @layer; the file
// is UTF-8, so dropping it is safe (a stray @charset would silently break the layer).
carbon = carbon.replace(/^@charset\s+"[^"]*";\s*/, "");

const src = readFileSync(join(pkgRoot, "src/carbon.css"), "utf8");
if (!src.includes(IMPORT)) {
  throw new Error(`build-css: expected import line not found in src/carbon.css:\n  ${IMPORT}`);
}
// `@import … layer(components)` assigns Carbon to the components layer; the inline
// equivalent is wrapping the same bytes in an explicit `@layer components { … }`.
const out = src.replace(IMPORT, `@layer components {\n${carbon}\n}`);

writeFileSync(join(pkgRoot, "dist/carbon.css"), out);
console.log(`build-css: inlined @carbon/styles (${(carbon.length / 1024) | 0} KiB) -> dist/carbon.css`);
