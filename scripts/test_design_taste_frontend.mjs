import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { walkFiles } from "./skill_test_helpers.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SKILLS_ROOT = path.join(REPO_ROOT, ".agents", "skills");
const TASTE_ROOT = path.join(SKILLS_ROOT, "design-taste-frontend");

test("vendored web/app skills retain upstream license/notice files and zero symlinks", () => {
  const requiredFiles = [
    "accessibility/LICENSE",
    "accessibility/NOTICE.md",
    "core-web-vitals/LICENSE",
    "core-web-vitals/NOTICE.md",
    "deep-research/LICENSE",
    "design-taste-frontend/LICENSE",
    "emil-design-eng/LICENSE",
    "gemini-frontend-design/LICENSE",
    "impeccable/LICENSE",
    "impeccable/NOTICE.md",
    "make-interfaces-feel-better/LICENSE",
    "mcp-builder/LICENSE.txt",
    "mcp-builder/NOTICE.md",
    "mobile-ios-design/LICENSE",
    "mobile-ios-design/NOTICE.md",
    "nodejs-backend-patterns/LICENSE",
    "nodejs-backend-patterns/NOTICE.md",
    "pci-compliance/LICENSE",
    "pci-compliance/NOTICE.md",
    "react-native-architecture/LICENSE",
    "react-native-architecture/NOTICE.md",
    "seo/LICENSE",
    "seo/NOTICE.md",
    "skill-creator/LICENSE.txt",
    "skill-creator/NOTICE.md",
    "stripe-best-practices/LICENSE",
    "stripe-best-practices/NOTICE.md",
    "supabase-postgres-best-practices/LICENSE",
    "supabase-postgres-best-practices/NOTICE.md",
    "unslop-anything/LICENSE",
    "web-design-guidelines/LICENSE",
    "web-perf/LICENSE",
    "web-perf/NOTICE.md",
    "web-quality-audit/LICENSE",
    "web-quality-audit/NOTICE.md",
    "webapp-testing/LICENSE.txt",
    "webapp-testing/NOTICE.md",
  ];
  for (const rel of requiredFiles) {
    assert.ok(
      fs.existsSync(path.join(SKILLS_ROOT, rel)),
      `Missing required vendored license/notice file: ${rel}`,
    );
  }
  const symlinks = walkFiles(TASTE_ROOT).filter((f) => f.isSymlink);
  assert.deepEqual(symlinks, [], "design-taste-frontend must contain zero symlinks");
});

test("design-taste-frontend omits blocked scrapers, Stop hook, and heavy demo media", () => {
  const omittedPaths = [
    "scripts/photos.mjs",
    "scripts/icons.mjs",
    "assets/photos",
    "assets/objects",
    "assets/components",
    "assets/layout/img",
    "assets/moments/_demo/credits.json",
    "hooks",
  ];
  for (const rel of omittedPaths) {
    assert.ok(
      !fs.existsSync(path.join(TASTE_ROOT, rel)),
      `Blocked upstream path must stay omitted: ${rel}`,
    );
  }
  assert.ok(
    !fs.existsSync(path.join(SKILLS_ROOT, "impeccable", "scripts")),
    "impeccable binary launcher directory must stay omitted",
  );
});

test("design-taste-frontend JS/MJS files pass node --check and preserve loopback/containment guards", () => {
  const allJs = walkFiles(TASTE_ROOT)
    .filter((f) => !f.isSymlink && (f.full.endsWith(".mjs") || f.full.endsWith(".js")))
    .map((f) => f.full);
  assert.ok(allJs.length >= 80, `Expected >= 80 JS/MJS files, found ${allJs.length}`);

  for (const file of allJs) {
    execFileSync(process.execPath, ["--check", file], { stdio: "pipe" });
  }

  const mjsFiles = allJs.filter((f) => f.endsWith(".mjs"));
  const serverFiles = mjsFiles.filter((f) => fs.readFileSync(f, "utf8").includes("createServer"));
  assert.ok(serverFiles.length >= 6, `Expected >= 6 local server scripts, found ${serverFiles.length}`);

  for (const srv of serverFiles) {
    const src = fs.readFileSync(srv, "utf8");
    const rel = path.relative(TASTE_ROOT, srv);
    assert.ok(src.includes("127.0.0.1"), `${rel}: local server must bind to 127.0.0.1`);
    assert.ok(!src.includes("0.0.0.0"), `${rel}: local server must never bind to 0.0.0.0`);
    assert.ok(src.includes("realpathSync"), `${rel}: local server must enforce realpathSync containment`);
    assert.ok(src.includes("path.relative") || src.includes("relative("), `${rel}: local server must enforce path.relative root check`);
    assert.match(
      src,
      /try\s*\{[^}]*decodeURIComponent\(/s,
      `${rel}: decodeURIComponent must be guarded inside try/catch`,
    );
  }
});

test("design-taste-frontend CLI smoke checks: start.mjs deal and layout/deal.mjs", () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "taste-smoke-"));
  try {
    const histFile = path.join(tmpDir, "history.json");
    const layoutHist = path.join(tmpDir, "layout-history.json");

    const dealOut = execFileSync(
      process.execPath,
      [
        path.join(TASTE_ROOT, "scripts", "start.mjs"),
        "deal",
        "--page",
        "software",
        "--trade",
        "saas",
        "--history",
        histFile,
      ],
      { cwd: tmpDir, encoding: "utf8", stdio: "pipe" },
    );
    assert.ok(dealOut.trim().length > 0, "start.mjs deal should emit palette/type options");

    const heroOut = execFileSync(
      process.execPath,
      [
        path.join(TASTE_ROOT, "assets", "layout", "deal.mjs"),
        "--type",
        "software",
        "--kind",
        "software",
        "--has",
        "setting",
        "--history",
        layoutHist,
      ],
      { cwd: tmpDir, encoding: "utf8", stdio: "pipe" },
    );
    assert.ok(heroOut.trim().length > 0, "assets/layout/deal.mjs should deal a hero layout");
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test("copy-lint.mjs rejects slop words and accepts clean copy", () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "copy-lint-"));
  try {
    const slopHtml = path.join(tmpDir, "slop.html");
    fs.writeFileSync(
      slopHtml,
      '<!doctype html><html lang="en"><body><h1>Elevate Your Seamless Journey</h1>' +
        "<p>Discover our revolutionary next-generation platform crafted to empower every team.</p>" +
        "</body></html>\n",
      "utf8",
    );
    const cleanHtml = path.join(tmpDir, "clean.html");
    fs.writeFileSync(cleanHtml, "<!doctype html><html><body><h1>Save settings</h1></body></html>", "utf8");
    function lintCopy(file, expectedStatus) {
      const result = spawnSync(
        process.execPath,
        [path.join(TASTE_ROOT, "scripts", "copy-lint.mjs"), file, "--kind", "software", "--json"],
        { cwd: tmpDir, encoding: "utf8" },
      );
      if (result.error) throw result.error;
      assert.equal(result.status, expectedStatus, result.stderr || result.stdout);
      const { files } = JSON.parse(result.stdout);
      assert.equal(files.length, 1);
      return files[0].findings.filter((finding) => finding.sev === "FAIL").map((finding) => finding.id);
    }
    assert.ok(lintCopy(slopHtml, 1).includes("copy-slop-word"), "Expected copy-slop-word failure");
    assert.deepEqual(lintCopy(cleanHtml, 0), []);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});
