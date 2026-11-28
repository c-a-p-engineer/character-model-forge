/** Optional Khronos validation with an explicitly supplied local validator package. */
import { createRequire } from "node:module";
import { readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";

const [packagePath, modelPath, reportPath] = process.argv.slice(2);
if (!reportPath) throw new Error("Usage: node validate_vrm_glb.mjs VALIDATOR_PACKAGE MODEL.vrm REPORT.json");
const require = createRequire(import.meta.url);
const validator = require(resolve(packagePath));
const report = await validator.validateBytes(new Uint8Array(await readFile(modelPath)), {
  uri: modelPath,
  maxIssues: 0,
});
await writeFile(reportPath,JSON.stringify(report,null,2)+"\n");
console.log(JSON.stringify({errors:report.issues.numErrors,warnings:report.issues.numWarnings}));
if (report.issues.numErrors) process.exitCode = 1;
