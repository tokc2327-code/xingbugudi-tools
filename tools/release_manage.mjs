#!/usr/bin/env node
/**
 * 项目发布归档管理（配置驱动）
 *
 * 真源：D:\AI操作规范指南\skills\release-archive\templates\release_manage.mjs
 * 使用前在项目根目录放一份 release.config.json（模板见同目录）。
 *
 * 命令：
 *   node tools/release_manage.mjs audit
 *   node tools/release_manage.mjs publish --tag <tag> --source <目录或文件> [--replace] [--notes <文件>]
 *   node tools/release_manage.mjs verify
 *   node tools/release_manage.mjs index
 *   node tools/release_manage.mjs share --tag <tag>
 *
 * 规则：
 * - 二进制发布包与分享包只保存在本机，不进入 Git。
 * - 最新版本只从 status = confirmed 的清单里按语义版本选出，文件修改时间不作依据。
 * - audit 只报告，不移动、不删除任何文件。
 */
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const STATUSES = new Set(["confirmed", "candidate", "archived", "missing-local"]);
const TODAY = new Date().toISOString().slice(0, 10);

function locateRoot() {
  // 脚本可放在 <项目根>/tools/ 下，也可与 release.config.json 同放项目根。
  const candidates = [path.resolve(__dirname, ".."), __dirname];
  for (const candidate of candidates) {
    if (!fs.existsSync(path.join(candidate, "release.config.json"))) continue;
    // 技能模板目录里放的是示例配置，不是项目根，跳过。
    if (path.basename(candidate) === "templates") continue;
    return candidate;
  }
  throw new Error(
    [
      "找不到可用的 release.config.json，无法继续。",
      "请把发布配置放到项目根目录（模板见 release-archive skill 的 templates/release.config.json），",
      "并把本脚本放到 <项目根>/tools/ 下；脚本也可以与配置同放在项目根。",
      `已查找：${candidates.map((item) => path.join(item, "release.config.json")).join("、")}`,
    ].join("\n"),
  );
}

const ROOT = locateRoot();

function readJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

function loadConfig() {
  const raw = readJson(path.join(ROOT, "release.config.json"));
  const paths = raw.paths || {};
  const artifact = raw.artifact || {};
  const config = {
    schemaVersion: raw.schemaVersion || 1,
    projectName: String(raw.projectName || path.basename(ROOT)),
    displayNameTemplate: String(raw.displayNameTemplate || "{project} {version}"),
    github: {
      owner: String((raw.github || {}).owner || ""),
      repo: String((raw.github || {}).repo || ""),
    },
    artifact: {
      prefix: String(artifact.prefix || ""),
      namePattern: String(artifact.namePattern || ""),
      kindRules: Array.isArray(artifact.kindRules) ? artifact.kindRules : [],
    },
    scanRoots: Array.isArray(raw.scanRoots) && raw.scanRoots.length ? raw.scanRoots : ["dist"],
    excludePathSegments: Array.isArray(raw.excludePathSegments) ? raw.excludePathSegments : [],
    paths: {
      releases: String(paths.releases || "releases"),
      archive: String(paths.archive || "archive/legacy-builds"),
      startFile: String(paths.startFile || "START-HERE.md"),
      indexMd: String(paths.indexMd || "RELEASE-INDEX.md"),
      auditMd: String(paths.auditMd || "FILE-AUDIT-REPORT.md"),
      shareNote: String(paths.shareNote || "SHARE-README.md"),
    },
  };

  const missing = [];
  if (!config.artifact.prefix) missing.push("artifact.prefix");
  if (!config.artifact.namePattern) missing.push("artifact.namePattern");
  if (missing.length) throw new Error(`release.config.json 缺少必填项：${missing.join("、")}`);

  try {
    config.artifact.nameRegex = new RegExp(config.artifact.namePattern, "i");
  } catch (error) {
    throw new Error(`release.config.json 的 artifact.namePattern 不是合法正则：${error.message}`);
  }
  return config;
}

const CONFIG = loadConfig();
const RELEASES_DIR = path.join(ROOT, CONFIG.paths.releases);
const ARCHIVE_DIR = path.join(ROOT, CONFIG.paths.archive);
const INDEX_JSON = path.join(RELEASES_DIR, "index.json");
const START_FILE = path.join(ROOT, CONFIG.paths.startFile);
const INDEX_MD = path.join(ROOT, CONFIG.paths.indexMd);
const AUDIT_MD = path.join(ROOT, CONFIG.paths.auditMd);
const PRIMARY_SCAN_ROOT = CONFIG.scanRoots[0];

const TOOL_REL = (() => {
  const scriptPath = process.argv[1] ? path.resolve(process.argv[1]) : "";
  const relative = scriptPath ? path.relative(ROOT, scriptPath).replaceAll("\\", "/") : "";
  return relative && !relative.startsWith("..") ? relative : "tools/release_manage.mjs";
})();

function parseOptions(values) {
  const result = {};
  for (let index = 0; index < values.length; index += 1) {
    const value = values[index];
    if (!value.startsWith("--")) continue;
    const key = value.slice(2);
    const next = values[index + 1];
    if (!next || next.startsWith("--")) {
      result[key] = true;
    } else {
      result[key] = next;
      index += 1;
    }
  }
  return result;
}

const args = process.argv.slice(2);
const command = args[0] || "help";
const options = parseOptions(args.slice(1));

function ensureDirectory(directory) {
  fs.mkdirSync(directory, { recursive: true });
}

function writeJson(filePath, value) {
  ensureDirectory(path.dirname(filePath));
  fs.writeFileSync(filePath, `${JSON.stringify(value, null, 2)}\n`, "utf8");
}

function writeText(filePath, value) {
  ensureDirectory(path.dirname(filePath));
  fs.writeFileSync(filePath, `${String(value).replace(/\s+$/, "")}\n`, "utf8");
}

function fileSha256(filePath) {
  const hash = createHash("sha256");
  const descriptor = fs.openSync(filePath, "r");
  const buffer = Buffer.allocUnsafe(1024 * 1024);
  try {
    let bytes = 0;
    while ((bytes = fs.readSync(descriptor, buffer, 0, buffer.length, null)) > 0) {
      hash.update(buffer.subarray(0, bytes));
    }
  } finally {
    fs.closeSync(descriptor);
  }
  return hash.digest("hex").toUpperCase();
}

function normalizedTag(tag) {
  return String(tag || "").trim();
}

function compactTag(tag) {
  return normalizedTag(tag).replace(/^v/, "").replace(/-(?:test|beta|alpha|rc\d*)$/i, "");
}

function artifactPrefix(tag) {
  return `${CONFIG.artifact.prefix}${compactTag(tag)}-`;
}

function parseVersion(tag) {
  const match = /^v?(\d+)\.(\d+)(?:\.(\d+))?/.exec(normalizedTag(tag));
  return match ? [Number(match[1]), Number(match[2]), Number(match[3] || 0)] : [0, 0, 0];
}

function compareVersion(left, right) {
  const a = parseVersion(left);
  const b = parseVersion(right);
  for (let index = 0; index < 3; index += 1) {
    if (a[index] !== b[index]) return a[index] - b[index];
  }
  return 0;
}

function relativeToRoot(filePath) {
  return path.relative(ROOT, filePath).replaceAll("\\", "/");
}

function releaseDirectory(tag) {
  return path.join(RELEASES_DIR, normalizedTag(tag));
}

function releaseManifestPath(tag) {
  return path.join(releaseDirectory(tag), "release.json");
}

function walkFiles(source, output = []) {
  const stat = fs.statSync(source);
  if (stat.isFile()) {
    output.push(source);
    return output;
  }
  for (const entry of fs.readdirSync(source, { withFileTypes: true })) {
    if (["node_modules", ".git"].includes(entry.name)) continue;
    const absolute = path.join(source, entry.name);
    if (entry.isDirectory()) {
      walkFiles(absolute, output);
    } else if (entry.isFile()) {
      output.push(absolute);
    }
  }
  return output;
}

function gitCommitForTag(tag) {
  try {
    return execFileSync("git", ["rev-parse", `${tag}^{commit}`], {
      cwd: ROOT,
      encoding: "utf8",
      windowsHide: true,
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
  } catch {
    return "";
  }
}

function githubEnabled() {
  return Boolean(CONFIG.github.owner && CONFIG.github.repo);
}

async function github(pathname) {
  return JSON.parse(execFileSync("gh", ["api", pathname], { encoding: "utf8" }));
}

async function fetchText(url) {
  const response = await fetch(url, {
    signal: AbortSignal.timeout(30000),
    headers: { "User-Agent": `${CONFIG.projectName}-release-manager` },
  });
  if (!response.ok) throw new Error(`下载失败 ${response.status}: ${url}`);
  return response.text();
}

async function fetchRelease(tag) {
  if (!githubEnabled()) return null;
  try {
    return await github(
      `/repos/${CONFIG.github.owner}/${CONFIG.github.repo}/releases/tags/${encodeURIComponent(tag)}`,
    );
  } catch (error) {
    console.warn(`无法读取 GitHub Release ${tag}: ${error.message}`);
    return null;
  }
}

async function expectedSha256(remoteAsset, remoteAssets) {
  if (/^sha256:[0-9a-f]{64}$/i.test(remoteAsset.digest)) return remoteAsset.digest.slice(7).toUpperCase();
  const sidecar = remoteAssets.find(
    (candidate) => candidate.name === `${remoteAsset.name}.sha256`,
  );
  if (!sidecar || !sidecar.browser_download_url) return "";
  try {
    const text = await fetchText(sidecar.browser_download_url);
    const match = /([A-Fa-f0-9]{64})/.exec(text);
    return match ? match[1].toUpperCase() : "";
  } catch {
    return "";
  }
}

function classifyAsset(name) {
  const lower = name.toLowerCase();
  for (const rule of CONFIG.artifact.kindRules) {
    if (!rule || !rule.kind) continue;
    const kind = String(rule.kind);
    if (rule.endsWith && lower.endsWith(String(rule.endsWith).toLowerCase())) return kind;
    if (rule.contains && lower.includes(String(rule.contains).toLowerCase())) return kind;
    if (rule.equals && lower === String(rule.equals).toLowerCase()) return kind;
  }
  if (lower.endsWith(".zip")) return "bundle";
  return "support";
}

function displayNameFor(version, remote) {
  if (remote && remote.name) return remote.name;
  return CONFIG.displayNameTemplate
    .replaceAll("{project}", CONFIG.projectName)
    .replaceAll("{version}", version);
}

async function commandPublish() {
  const tag = normalizedTag(options.tag);
  const source = options.source ? path.resolve(String(options.source)) : "";
  if (!tag || !source) {
    throw new Error(`用法: node ${TOOL_REL} publish --tag <tag> --source <目录或文件>`);
  }
  if (!fs.existsSync(source)) throw new Error(`来源不存在：${source}`);
  const directory = releaseDirectory(tag);
  if (fs.existsSync(directory) && !options.replace) {
    throw new Error(`版本目录已存在，默认不覆盖：${directory}`);
  }
  if (fs.existsSync(directory) && options.replace) {
    fs.rmSync(directory, { recursive: true, force: true });
  }

  const remote = await fetchRelease(tag);
  const remoteAssets = (remote && remote.assets) || [];
  const sourceFiles = walkFiles(source);
  const supportDirectory = path.join(directory, "deliverables");
  const checksumsDirectory = path.join(directory, "checksums");
  const candidateDirectory = path.join(ARCHIVE_DIR, tag);
  ensureDirectory(supportDirectory);
  ensureDirectory(checksumsDirectory);

  const localCandidates = sourceFiles.filter((filePath) => {
    const name = path.basename(filePath).toLowerCase();
    return (
      (name.endsWith(".zip") || name.endsWith(".exe") || name.endsWith(".apk")) &&
      (name.startsWith(artifactPrefix(tag).toLowerCase()) ||
        remoteAssets.some((asset) => asset.name.toLowerCase() === name))
    );
  });
  const localByName = new Map(
    localCandidates.map((filePath) => [path.basename(filePath), filePath]),
  );

  const assetNames = new Set([
    ...remoteAssets
      .filter((asset) => /\.(zip|exe|apk)$/i.test(asset.name))
      .map((asset) => asset.name),
    ...localCandidates.map((filePath) => path.basename(filePath)),
  ]);
  const localArtifacts = [];
  const candidateFiles = [];
  for (const name of [...assetNames].sort()) {
    const remoteAsset = remoteAssets.find((asset) => asset.name === name) || null;
    const localSource = localByName.get(name) || null;
    const expected = remoteAsset ? await expectedSha256(remoteAsset, remoteAssets) : "";
    const entry = {
      kind: classifyAsset(name),
      fileName: name,
      remoteUrl: remoteAsset ? remoteAsset.browser_download_url : "",
      remoteSize: remoteAsset ? remoteAsset.size : null,
      localPath: "",
      localSize: null,
      sha256: expected,
      shaSource: expected ? "github" : "",
      localStatus: "github-only",
    };
    if (localSource) {
      const computed = fileSha256(localSource);
      if (expected && expected !== computed) {
        const destination = path.join(candidateDirectory, name);
        ensureDirectory(candidateDirectory);
        if (!fs.existsSync(destination)) fs.copyFileSync(localSource, destination);
        candidateFiles.push({
          fileName: name,
          localPath: relativeToRoot(destination),
          localSize: fs.statSync(destination).size,
          computedSha256: computed,
          expectedSha256: expected,
          status: "candidate-mismatch",
        });
        localArtifacts.push(entry);
        continue;
      }
      const destination = path.join(supportDirectory, name);
      fs.copyFileSync(localSource, destination);
      entry.localPath = relativeToRoot(destination);
      entry.localSize = fs.statSync(destination).size;
      entry.sha256 = computed;
      entry.shaSource = expected ? "github+computed" : "computed";
      entry.localStatus = "verified";
    }
    localArtifacts.push(entry);
  }

  const checksumLines = localArtifacts
    .filter((artifact) => artifact.localPath && artifact.sha256)
    .map((artifact) => `${artifact.sha256}  ${artifact.fileName}`);
  writeText(
    path.join(checksumsDirectory, "SHA256SUMS.txt"),
    checksumLines.length ? checksumLines.join("\n") : "当前版本没有本地二进制可校验。",
  );

  const notesPath = path.join(directory, "RELEASE_NOTES.md");
  const notesSource = options.notes ? path.resolve(String(options.notes)) : "";
  if (notesSource && fs.existsSync(notesSource)) {
    fs.copyFileSync(notesSource, notesPath);
  } else {
    const body =
      (remote && remote.body && remote.body.trim()) ||
      `# ${(remote && remote.name) || tag}\n\n正式发布时间：${(remote && remote.published_at) || TODAY}`;
    writeText(notesPath, body.replace(/^# .+$/m, `# ${(remote && remote.name) || tag}`));
  }

  const version = compactTag(tag);
  const manifest = {
    schemaVersion: 1,
    tag,
    version,
    displayName: displayNameFor(version, remote),
    status: remote ? "confirmed" : "candidate",
    publishedAt: (remote && remote.published_at) || options["published-at"] || "",
    verificationDate: TODAY,
    gitCommit: gitCommitForTag(tag) || options["git-commit"] || "",
    githubRelease: (remote && remote.html_url) || options["github-url"] || "",
    artifacts: localArtifacts,
    candidateFiles,
    remoteSupportAssets: remoteAssets
      .filter((asset) => !/\.(zip|exe|apk)$/i.test(asset.name))
      .map((asset) => ({
        name: asset.name,
        size: asset.size,
        url: asset.browser_download_url,
      })),
    sharePack: {
      fileName: `${tag}-share.zip`,
      localPath: `${CONFIG.paths.releases}/${tag}/share/${tag}-share.zip`,
      generatedAt: "",
    },
  };
  if (!STATUSES.has(manifest.status)) throw new Error(`非法状态：${manifest.status}`);
  writeJson(releaseManifestPath(tag), manifest);
  console.log(`已建立发布清单：${relativeToRoot(releaseManifestPath(tag))}`);
  await commandIndex();
}

function loadReleases() {
  if (!fs.existsSync(RELEASES_DIR)) return [];
  return fs
    .readdirSync(RELEASES_DIR, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map((entry) => releaseManifestPath(entry.name))
    .filter((filePath) => fs.existsSync(filePath))
    .map((filePath) => readJson(filePath))
    .filter((release) => STATUSES.has(release.status))
    .sort((left, right) => compareVersion(right.tag, left.tag));
}

function latestConfirmed(releases) {
  return releases.find((release) => release.status === "confirmed") || null;
}

function localArtifacts(release) {
  return (release.artifacts || []).filter(
    (artifact) => artifact.localPath && fs.existsSync(path.join(ROOT, artifact.localPath)),
  );
}

async function commandIndex() {
  const releases = loadReleases();
  const latest = latestConfirmed(releases);
  const index = {
    schemaVersion: 1,
    generatedAt: new Date().toISOString(),
    latestTag: latest ? latest.tag : "",
    releases: releases.map((release) => ({
      tag: release.tag,
      version: release.version,
      status: release.status,
      publishedAt: release.publishedAt,
      gitCommit: release.gitCommit,
      githubRelease: release.githubRelease,
      localArtifacts: localArtifacts(release).length,
      totalArtifacts: (release.artifacts || []).length,
      candidateFiles: (release.candidateFiles || []).length,
      sharePack: release.sharePack || null,
    })),
  };
  writeJson(INDEX_JSON, index);

  if (latest) {
    const rows = (latest.artifacts || []).map((artifact) => {
      const local = artifact.localPath || "未在本机归档";
      const state = artifact.localStatus === "verified" ? "已校验" : "GitHub 可下载";
      return `| ${artifact.kind} | ${artifact.fileName} | ${state} | \`${local}\` |`;
    });
    const sharePath = latest.sharePack ? latest.sharePack.localPath : "";
    const shareExists = sharePath && fs.existsSync(path.join(ROOT, sharePath));
    const shareText = shareExists
      ? `\`${sharePath}\``
      : `尚未生成。生成命令：\`node ${TOOL_REL} share --tag ${latest.tag}\``;
    const candidateRows = (latest.candidateFiles || []).map(
      (candidate) =>
        `| ${candidate.fileName} | ${candidate.status} | \`${candidate.localPath}\` | \`${candidate.computedSha256}\` |`,
    );
    writeText(
      START_FILE,
      `# 从这里开始

> 本文件由 \`${TOOL_REL} index\` 生成，请勿手工维护。

## 最新正式交付版本

| 项目 | 值 |
|---|---|
| 版本 | **${latest.tag}** |
| 状态 | ${latest.status} |
| 发布时间 | ${latest.publishedAt || "未记录"} |
| Git 提交 | \`${latest.gitCommit || "未记录"}\` |
| GitHub Release | ${latest.githubRelease || "未记录"} |
| 确认日期 | ${latest.verificationDate || TODAY} |

## 官方交付文件

| 类型 | 文件 | 本地状态 | 路径 |
|---|---|---|---|
${rows.join("\n")}

## 本地候选文件

${candidateRows.length
  ? `| 文件 | 状态 | 本地路径 | 本地 SHA-256 |
|---|---|---|---|
${candidateRows.join("\n")}`
  : "无。"}

## 最新分享包

${shareText}

## 使用规则

1. 以本文件中的版本和路径为准，不要按文件修改时间猜测。
2. 二进制发布包只保存在本机，不进入 Git。
3. 分享前执行 \`node ${TOOL_REL} verify\`。
4. 历史版本见 \`${CONFIG.paths.indexMd}\`，完整整理记录见 \`${CONFIG.paths.auditMd}\`。
`,
    );
  } else {
    writeText(
      START_FILE,
      "# 从这里开始\n\n> 尚未建立任何已确认的正式版本清单。请先运行发布归档命令。\n",
    );
  }

  const tableRows = releases.map((release) => {
    const share = release.sharePack ? release.sharePack.localPath : "";
    const shareExists = share && fs.existsSync(path.join(ROOT, share));
    const localCount = localArtifacts(release).length;
    const candidateCount = (release.candidateFiles || []).length;
    return `| ${release.tag} | ${release.status} | ${release.publishedAt || ""} | ${
      release.gitCommit || ""
    } | ${localCount}/${(release.artifacts || []).length} | ${candidateCount} | ${
      shareExists ? `\`${share}\`` : "未生成"
    } | ${release.githubRelease || ""} |`;
  });
  writeText(
    INDEX_MD,
    `# 发布索引

> 本文件由 \`${TOOL_REL} index\` 生成，请勿手工维护。

| 版本标签 | 状态 | 发布时间 | Git 提交 | 本地资源 | 本地候选 | 分享包 | GitHub Release |
|---|---|---|---|---:|---:|---|---|
${tableRows.join("\n")}

## 状态说明

- \`confirmed\`：有 GitHub Release、版本标签和本地或远端交付证据。
- \`candidate\`：只有本地候选文件，尚未确认正式发布。
- \`archived\`：保留的历史资料，不再作为最新交付。
- \`missing-local\`：官方发布存在，但本机没有对应交付包。
`,
  );
  console.log(`已更新索引：${relativeToRoot(INDEX_JSON)}`);
}

async function commandVerify() {
  const releases = loadReleases();
  let failures = 0;
  for (const release of releases) {
    let changed = false;
    for (const artifact of release.artifacts || []) {
      if (!artifact.localPath) {
        artifact.localStatus = "github-only";
        continue;
      }
      const filePath = path.join(ROOT, artifact.localPath);
      if (!fs.existsSync(filePath)) {
        artifact.localStatus = "missing";
        failures += 1;
        continue;
      }
      const computed = fileSha256(filePath);
      artifact.localSize = fs.statSync(filePath).size;
      if (artifact.sha256 && computed !== artifact.sha256) {
        artifact.localStatus = "sha-mismatch";
        failures += 1;
      } else {
        artifact.sha256 = artifact.sha256 || computed;
        artifact.localStatus = "verified";
      }
      changed = true;
    }
    const sharePath = release.sharePack ? release.sharePack.localPath : "";
    if (sharePath && fs.existsSync(path.join(ROOT, sharePath))) {
      release.sharePack.generatedAt = release.sharePack.generatedAt || new Date().toISOString();
      changed = true;
    }
    for (const candidate of release.candidateFiles || []) {
      const filePath = path.join(ROOT, candidate.localPath);
      if (!fs.existsSync(filePath)) {
        candidate.status = "candidate-missing";
        failures += 1;
        changed = true;
        continue;
      }
      const computed = fileSha256(filePath);
      candidate.localSize = fs.statSync(filePath).size;
      if (computed !== candidate.computedSha256) {
        candidate.status = "candidate-sha-mismatch";
        failures += 1;
      } else {
        candidate.status = "candidate-mismatch";
      }
      changed = true;
    }
    if (changed) writeJson(releaseManifestPath(release.tag), release);
  }
  if (failures) throw new Error(`校验失败项：${failures}`);
  console.log(`发布校验通过：${releases.length} 个版本。`);
}

async function commandShare() {
  const tag = normalizedTag(options.tag);
  if (!tag) throw new Error(`用法: node ${TOOL_REL} share --tag <tag>`);
  const manifestPath = releaseManifestPath(tag);
  if (!fs.existsSync(manifestPath)) throw new Error(`找不到发布清单：${manifestPath}`);
  const release = readJson(manifestPath);
  const directory = releaseDirectory(tag);
  const shareDirectory = path.join(directory, "share");
  const temporaryDirectory = path.join(shareDirectory, `.tmp-${process.pid}`);
  const targetZip = path.join(shareDirectory, `${tag}-share.zip`);
  if (fs.existsSync(targetZip)) throw new Error(`分享包已存在，默认不覆盖：${targetZip}`);
  ensureDirectory(temporaryDirectory);

  const localOnly = (release.artifacts || []).filter((artifact) => artifact.localPath);
  const lines = localOnly.map((artifact) => `${artifact.sha256}  ${artifact.fileName}`).join("\n");
  writeText(path.join(temporaryDirectory, "SHA256SUMS.txt"), lines || "无本地二进制。");
  fs.copyFileSync(
    path.join(directory, "RELEASE_NOTES.md"),
    path.join(temporaryDirectory, "RELEASE_NOTES.md"),
  );
  writeJson(path.join(temporaryDirectory, "manifest.json"), {
    schemaVersion: 1,
    tag: release.tag,
    version: release.version,
    gitCommit: release.gitCommit,
    githubRelease: release.githubRelease,
    artifacts: release.artifacts || [],
    generatedAt: new Date().toISOString(),
  });
  writeText(
    path.join(temporaryDirectory, CONFIG.paths.shareNote),
    `# ${release.displayName || release.tag} 分享说明

这是轻量分享包，不包含 Windows 或移动端二进制。

## 官方下载

${release.githubRelease || "尚未记录 GitHub Release 地址"}

## 版本证据

- 版本标签：\`${release.tag}\`
- Git 提交：\`${release.gitCommit || "未记录"}\`
- 发布时间：${release.publishedAt || "未记录"}

## 校验

正式交付文件的 SHA-256 见同目录 \`SHA256SUMS.txt\` 和 \`manifest.json\`。
转发给用户时，请同时提供本包和上面的下载地址。

## 本地归档

二进制只保存在本机发布目录，不进入 Git。
`,
  );

  execFileSync("tar.exe", ["-a", "-c", "-f", targetZip, "-C", temporaryDirectory, "."], {
    stdio: "inherit",
  });
  fs.rmSync(temporaryDirectory, { recursive: true, force: true });
  release.sharePack = {
    fileName: path.basename(targetZip),
    localPath: relativeToRoot(targetZip),
    generatedAt: new Date().toISOString(),
  };
  writeJson(manifestPath, release);
  await commandIndex();
  console.log(`已生成分享包：${relativeToRoot(targetZip)}`);
}

function releaseLikeFile(filePath) {
  const name = path.basename(filePath);
  if (!CONFIG.artifact.nameRegex.test(name)) return false;
  const segments = path.resolve(filePath).split(/[\\/]/);
  return !segments.some((segment) => CONFIG.excludePathSegments.includes(segment));
}

async function commandAudit() {
  const roots = CONFIG.scanRoots
    .map((root) => (path.isAbsolute(root) ? root : path.join(ROOT, root)))
    .filter((directory) => fs.existsSync(directory));
  const seen = new Set();
  const candidates = [];
  for (const source of roots) {
    for (const filePath of walkFiles(source)) {
      if (!releaseLikeFile(filePath)) continue;
      const resolved = path.resolve(filePath);
      if (seen.has(resolved)) continue;
      seen.add(resolved);
      const stat = fs.statSync(resolved);
      candidates.push({
        path: resolved,
        name: path.basename(resolved),
        size: stat.size,
        modifiedAt: stat.mtime.toISOString(),
        sha256: fileSha256(resolved),
      });
    }
  }
  const releases = loadReleases();
  const latest = latestConfirmed(releases);
  const candidateRows = releases.flatMap((release) =>
    (release.candidateFiles || []).map(
      (candidate) =>
        `| ${release.tag} | \`${candidate.localPath}\` | ${candidate.localSize} | \`${candidate.computedSha256}\` | \`${candidate.expectedSha256}\` | ${candidate.status} |`,
    ),
  );
  const rows = candidates.map(
    (item) => `| \`${item.path}\` | ${item.size} | ${item.modifiedAt} | \`${item.sha256}\` |`,
  );
  writeText(
    AUDIT_MD,
    `# 文件整理报告

> 本文件由 \`node ${TOOL_REL} audit\` 生成，只报告，不移动或删除文件。

## 最新版本判定

| 项目 | 值 |
|---|---|
| 最新确认版本 | ${latest ? latest.tag : "未确认"} |
| Git 提交 | \`${latest ? latest.gitCommit : "未确认"}\` |
| GitHub Release | ${latest ? latest.githubRelease : "未确认"} |
| 判定依据 | GitHub Release + Git 标签 + 本地 SHA 校验 |
| 判定时间 | ${TODAY} |

## 本机候选发布文件

| 文件 | 字节 | 修改时间 | SHA-256 |
|---|---:|---|---|
${rows.join("\n")}

## 本地候选文件

${candidateRows.length
  ? `| 版本 | 文件 | 字节 | 本地 SHA-256 | GitHub 期望 SHA-256 | 状态 |
|---|---|---:|---|---|---|
${candidateRows.join("\n")}`
  : "无。"}

## 归档规则

- \`${CONFIG.paths.releases}/<tag>/deliverables/\`：正式交付包，本地保存，不进入 Git。
- \`${CONFIG.paths.releases}/<tag>/share/\`：轻量分享包，本地保存，不进入 Git。
- \`${CONFIG.paths.releases}/<tag>/checksums/\`：校验文本，进入 Git。
- \`${CONFIG.paths.archive}/\`：已确认废弃但仍需保留的构建产物。
- \`${PRIMARY_SCAN_ROOT}/\` 和用户输出目录保持原状，不作为正式发布索引。
`,
  );
  console.log(`已生成整理报告：${relativeToRoot(AUDIT_MD)}`);
}

async function main() {
  switch (command) {
    case "audit":
      await commandAudit();
      break;
    case "publish":
      await commandPublish();
      break;
    case "verify":
      await commandVerify();
      break;
    case "index":
      await commandIndex();
      break;
    case "share":
      await commandShare();
      break;
    default:
      console.log(`${CONFIG.projectName} 发布管理工具

配置文件：release.config.json
项目根目录：${ROOT}

用法：
  node ${TOOL_REL} audit
  node ${TOOL_REL} publish --tag <tag> --source <目录或文件> [--replace] [--notes <文件>]
  node ${TOOL_REL} verify
  node ${TOOL_REL} index
  node ${TOOL_REL} share --tag <tag>`);
  }
}

main().catch((error) => {
  console.error(`错误：${error.message}`);
  process.exitCode = 1;
});

