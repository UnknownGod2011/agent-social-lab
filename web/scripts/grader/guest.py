"""Guest only. Bound an offline browser before accepting a sealed workshop build."""
import ctypes as c
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

CHROME = "/usr/lib/chromium/chromium-headless-shell"
BINARY = "3be2498ee8408da24d30030fb71dd4ee635fe7d81434eab9eccba797202d44e7"
ROOT = Path("/sys/fs/cgroup")
LIMITS = {"memory.max": "536870912", "memory.swap.max": "0", "pids.max": "96", "cpu.max": "100000 100000"}


def require(test, message):
    if not test:
        raise RuntimeError(message)


def socket_filter():
    """Prevent host VM socket access even inside a new network namespace."""
    class Arg(c.Structure):
        _fields_ = [("index", c.c_uint), ("op", c.c_int), ("a", c.c_uint64), ("b", c.c_uint64)]

    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.restype = c.c_void_p
    ctx = c.c_void_p(lib.seccomp_init(0x7fff0000))  # SCMP_ACT_ALLOW
    require(ctx.value, "seccomp setup")
    syscall = lib.seccomp_syscall_resolve_name(b"socket")
    require(syscall >= 0, "socket syscall")
    # AF_VSOCK, AF_PACKET, AF_BLUETOOTH, AF_XDP. EPERM even for unprivileged sockets.
    for family in (40, 17, 31, 44):
        rule = Arg(0, 4, family, 0)  # SCMP_CMP_EQ
        require(lib.seccomp_rule_add_array(ctx, 0x50001, syscall, 1, c.byref(rule)) == 0, "socket rule")
    import fcntl
    fd = fcntl.fcntl(os.memfd_create("socket-filter"), fcntl.F_DUPFD_CLOEXEC, 8)
    require(lib.seccomp_export_bpf(ctx, fd) == 0, "filter export")
    lib.seccomp_release(ctx)
    os.lseek(fd, 0, 0)
    return fd


def command(fd):
    cmd = ["setpriv", "--reuid", "10001", "--regid", "10001", "--clear-groups", "--no-new-privs",
           "bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--cap-drop", "ALL",
           "--clearenv", "--setenv", "HOME", "/tmp", "--setenv", "LANG", "C.UTF-8",
           "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
           "--dev", "/dev", "--proc", "/proc", "--size", "67108864", "--tmpfs", "/dev/shm",
           "--size", "100663296", "--tmpfs", "/tmp", "--chdir", "/tmp", "--hostname", "worker",
           "--seccomp", str(fd)]
    for path in ("/usr/lib/chromium", "/usr/lib/x86_64-linux-gnu", "/usr/lib64",
                 "/usr/share/fonts", "/usr/share/fontconfig", "/etc/fonts", "/etc/ld.so.cache",
                 "/etc/passwd", "/etc/group"):
        cmd.extend(["--ro-bind", path, path])
    return cmd + ["--remount-ro", "/", "--", CHROME, "--disable-gpu", "--disable-background-networking",
                  "--user-data-dir=/tmp/profile", "--remote-debugging-pipe", "about:blank"]


def inspect(proc, group):
    start = time.monotonic()
    while proc.poll() is None and time.monotonic() - start < 13:
        found = set()
        for pid in (group / "cgroup.procs").read_text().split():
            path = Path("/proc") / pid
            try:
                cmd = (path / "cmdline").read_bytes().replace(b"\0", b" ")
                renderer = b" --type=renderer " in cmd
                if not cmd.startswith(CHROME.encode() + b" ") or (not renderer and b" --type=" in cmd):
                    continue
                status = dict(line.split(":", 1) for line in (path / "status").read_text().splitlines())
                if int(status["Seccomp_filters"]) < (2 if renderer else 1):
                    continue
                require(status["Uid"].split() == ["10001"] * 4 and int(status["CapEff"], 16) == 0, "uid")
                require(status["NoNewPrivs"].strip() == "1" and status["Seccomp"].strip() == "2", "seccomp")
                require(len(status["NSpid"].split()) >= (3 if renderer else 2), "renderer PID namespace")
                for ns in ("user", "net", "pid", "mnt", "ipc"):
                    require(not (path / "ns" / ns).samefile("/proc/self/ns/" + ns), ns)
                interfaces = (path / "net/dev").read_text().splitlines()[2:]
                require([s.split(":")[0].strip() for s in interfaces] == ["lo"], "network")
                routes = (path / "net/route").read_text().strip().splitlines()
                require(not routes or (len(routes) == 1 and routes[0].startswith("Iface")), "route")
                if not renderer:
                    require((path / "root" / CHROME[1:]).is_file(), "missing browser")
                    require(not any((path / "root" / p).exists() for p in
                                    ("mnt/c", "usr/lib/wsl", "root/grade.py", "workspace", "run", "init")), "files")
                found.add(renderer)
                if len(found) == 2:
                    return
            except (FileNotFoundError, ProcessLookupError):
                continue
        time.sleep(.05)
    raise RuntimeError("No verified renderer")


def main():
    require(os.getuid() == 0 and not Path("/mnt/c/Users").exists(), "dedicated guest required")
    require(sha256(Path(CHROME).read_bytes()).hexdigest() == BINARY, "browser changed")
    (ROOT / "cgroup.subtree_control").write_text("+cpu +memory +pids")
    group = ROOT / ("btt-" + uuid.uuid4().hex)
    group.mkdir()
    try:
        for name, value in LIMITS.items():
            (group / name).write_text(value)
            require((group / name).read_text().strip() == value, name)
        fd = socket_filter()

        def setup():
            (group / "cgroup.procs").write_text("0")

        # Map the transport in a trusted outer shell before entering the namespace.
        proc = subprocess.Popen(["/bin/sh", "-ec", 'exec "$@" 3<&0 4>&1 </dev/null >/dev/null',
                                 "run", *command(fd)], env={"PATH": "/usr/bin:/bin"}, pass_fds=[fd],
                                stderr=subprocess.DEVNULL, preexec_fn=setup)
        os.close(fd)
        inspect(proc, group)
        print("BTT-SAFE", file=sys.stderr, flush=True)
        sys.exit(proc.wait(timeout=90))
    finally:
        (group / "cgroup.kill").write_text("1")
        if 'proc' in locals():
            proc.wait(timeout=3)
        for attempt in range(50):
            if not (group / "cgroup.procs").read_text().strip():
                break
            time.sleep(.02)
        group.rmdir()


if __name__ == "__main__":
    main()
