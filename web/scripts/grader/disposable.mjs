// Keep the driver and workflow code on the host. Chrome sees only responses to
// its own requests. No debugger port is opened on the host or container.
import { execFileSync, spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { chromium } from "playwright-core";
import { grade } from "./browser.mjs";

const limits = [
  "--rm", "--init", "--pull=never", "--network=none", "--read-only", "--cap-drop=ALL",
  "--security-opt=no-new-privileges", "--cpus=1", "--memory=512m", "--memory-swap=512m",
  "--pids-limit=96", "--tmpfs=/tmp:rw,nosuid,nodev,noexec,size=96m", "--shm-size=64m",
];

function docker(...args) {
  return execFileSync("docker", args, { encoding: "utf8", timeout: 20000 }).trim();
}

export function verifyImage() {
  const image = docker("image", "inspect", "--format", "{{.Id}}", "btt-browser:transfer-1");
  // Check inside the same runtime policy, before opening a page.
  const probe = `
    test "$(id -u)" = 10001
    test "$(ls /sys/class/net)" = lo
    test "$(cat /sys/fs/cgroup/memory.max)" = 536870912
    test "$(cat /sys/fs/cgroup/pids.max)" = 96
    test "$(cat /sys/fs/cgroup/cpu.max)" = "100000 100000"
    test ! -e /var/run/docker.sock
    test ! -e /workspace
    test ! -e /tmp/profile
    test -z "$(env | cut -d= -f1 | grep -Ev '^(HOME|PATH|HOSTNAME|PWD|TERM|SHLVL|_)$')"
    grep -q '^CapEff:[[:space:]]*0000000000000000$' /proc/self/status
    grep -q '^NoNewPrivs:[[:space:]]*1$' /proc/self/status
    /usr/lib/chromium/chromium-headless-shell --version
  `;
  const version = docker("run", ...limits, "--entrypoint=/bin/sh", image, "-ec", probe);
  console.log("Disposable browser · " + version + " · " + image);
  return image;
}

// Chrome's debugging pipe is a stream of NUL-terminated UTF-8 JSON records.
export function transport(child) {
  const limit = 8_000_000;
  const buffer = Buffer.alloc(limit);
  let bytes = 0, closed = false;
  function end(reason) {
    if (closed) return;
    closed = true;
    pipe.onclose?.(reason);
  }
  const pipe = {
    send(message) {
      const record = JSON.stringify(message);
      if (Buffer.byteLength(record) > limit) throw Error("Oversize driver record");
      if (!closed) child.stdin.write(record + "\0");
    },
    close() { child.stdin.end(); },
  };
  child.stdout.on("data", chunk => {
    if (closed) return;
    try {
      for (let start = 0; start < chunk.length;) {
        const nul = chunk.indexOf(0, start);
        const part = chunk.subarray(start, nul < 0 ? chunk.length : nul);
        if (bytes + part.length > limit) throw Error("Oversize browser record");
        bytes += part.copy(buffer, bytes);
        if (nul < 0) break;
        pipe.onmessage(JSON.parse(buffer.toString("utf8", 0, bytes)));
        bytes = 0;
        start = nul + 1;
      }
    } catch {
      end("Invalid browser transport");
      pipe.close();
    }
  });
  child.stdin.on("error", () => end("Browser pipe closed"));
  child.stdout.on("error", () => end("Browser output closed"));
  child.on("error", () => end("Browser unavailable"));
  child.on("close", code => end("Browser process exited " + code));
  return pipe;
}

export async function disposableGrade(image, build, suite) {
  const name = "btt-" + randomBytes(12).toString("hex");
  const child = spawn("docker", ["run", "-i", "--name", name, ...limits, image],
    { windowsHide: true, timeout: 120000 });
  let diagnostics = "";
  child.stderr.on("data", chunk => { diagnostics = (diagnostics + chunk).slice(-1000); });
  let browser;
  try {
    browser = await chromium.connectOverCDP(transport(child), { timeout: 20000 });
    return await grade(browser, build, suite);
  } catch (error) {
    return { id: build.id, digest: build.digest, score: null, outage: String(error) + diagnostics };
  } finally {
    await browser?.close();
    child.stdin.end();
    // EOF closes Chrome. The container's own timeout also covers driver death.
  }
}
