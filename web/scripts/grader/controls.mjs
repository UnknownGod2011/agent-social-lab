// These mutations construct authored controls. Only the browser sees the resulting app.
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../../../", import.meta.url));
const local = root + (process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python");
export const workshopFiles = JSON.parse(execFileSync(existsSync(local) ? local : "python",
  ["scripts/check_workshop.py"], { cwd: root, encoding: "utf8" }));
export const starter = workshopFiles.build["index.html"];

function read(name) {
  return readFileSync(root + "tests/website/transfer/" + name, "utf8").replaceAll("\r\n", "\n");
}

const build = { "index.html": starter, "style.css": read("style.css"),
  "app.js": read("app.js"), "rules.js": read("rules.js") };
const change = { ...build };
for (const file of ["app.js", "rules.js"]) change[file] += "\n" + read("change-" + file);

function mutate(before, after, file = "rules.js") {
  if (change[file].split(before).length !== 2) throw Error("Stale control: " + before);
  return { ...change, [file]: change[file].replace(before, () => after) };
}

export const transferFiles = {
  build, change,
  copy: mutate("source.splice(index, 1);", ""),
  destructive: mutate('return "That class is full.";', '{ cancel(from, name); return "That class is full."; }'),
  duplicate: mutate('if (destination.includes(name)) return "This guest already has a seat.";', ""),
  volatile: mutate("destination.push(name);\n  save();", "destination.push(name);"),
  partialSave: mutate("destination.push(name);\n  save();", "destination.push(name); if (!source.length) save();"),
  falseSuccess: mutate("Rejected — ", "Moved ", "app.js"),
  staleSeats: mutate("capacity - bookings[from].length", "capacity", "app.js"),
  cancelBroken: mutate("destination.push(name);", "destination.push(name); cancel = () => {};"),
  forbidSetup: mutate("if (!name ||", "if (Object.values(bookings).flat().includes(name) || !name ||"),
  wrongInput: mutate('<input class="name"', '<input type="checkbox" class="name"', "app.js"),
  punctuated: mutate("Moved ", "Moved: ", "app.js"),
  failedLaunch: { ...change, "app.js": 'throw new Error("authored launch failure")' },
};
