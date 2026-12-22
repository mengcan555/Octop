import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const outDir = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  "../../src/octop/dashboard",
);

// 2026-12-22 17:03 打包前去掉输出目录的只读属性，避免 Windows 上清空目录报 EPERM
function unlock(dir) {
  if (!fs.existsSync(dir)) return;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    try {
      fs.chmodSync(full, entry.isDirectory() ? 0o777 : 0o666);
    } catch {
      // The running server may still have the file open.
    }
    if (entry.isDirectory()) unlock(full);
  }
}

unlock(outDir);
