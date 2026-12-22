import { spawn } from "node:child_process";

// 2026-12-22 17:03 Windows 下也能把 BUILD_FAST 传给 vite
const child = spawn("npx", ["vite", "build"], {
  stdio: "inherit",
  shell: true,
  env: { ...process.env, BUILD_FAST: "1" },
});

child.on("exit", (code) => {
  process.exit(code ?? 1);
});
