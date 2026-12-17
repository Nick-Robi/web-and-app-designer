import fs from "node:fs";
import path from "node:path";

export function walkFiles(dir) {
  const results = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isSymbolicLink()) {
      results.push({ full, isSymlink: true });
      continue;
    }
    if (entry.isDirectory()) {
      results.push(...walkFiles(full));
    } else if (entry.isFile()) {
      results.push({ full, isSymlink: false });
    }
  }
  return results;
}
