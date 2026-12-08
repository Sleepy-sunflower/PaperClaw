"""Install verified, project-local tools for the host running the acceptance gates."""
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

NODE = "24.18.0"
GITLEAKS = "8.30.1"
# SHA-256 from nodejs.org/dist/v24.18.0/SHASUMS256.txt and the v8.30.1 release.
DIGESTS = {
    "linux-x64": ("55aa7153f9d88f28d765fcdad5ae6945b5c0f98a36881703817e4c450fa76742", "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb"),
    "linux-arm64": ("58c9520501f6ae2b52d5b210444e24b9d0c029a58c5011b797bc1fe7105886f6", "e4a487ee7ccd7d3a7f7ec08657610aa3606637dab924210b3aee62570fb4b080"),
    "win-x64": ("0ae68406b42d7725661da979b1403ec9926da205c6770827f33aac9d8f26e821", "d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e"),
    "win-arm64": ("f274669adb93b1fd0fbf8f21fd078609e9dcc84333d4f2718d2dde3f9a161a01", "b95f5e4f5c425cedca7ee203d9afd29597e692c4924a12ed42f970537c72cc0f"),
}


def install_archive(cache, name, url, digest, executable):
    target = cache / f"{name}-{digest[:12]}"
    if (target / executable).is_file():
        return target
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        archive = Path(tmp) / "download"
        try:
            with urllib.request.urlopen(url, timeout=90) as response, archive.open("wb") as output:
                shutil.copyfileobj(response, output)
        except OSError as error:
            raise RuntimeError(f"{name} 下载未完成，请检查网络或磁盘后重试") from error
        with archive.open("rb") as data:
            if hashlib.file_digest(data, "sha256").hexdigest() != digest:
                raise RuntimeError(f"{name} 下载校验失败，请重试")
        extracted = Path(tmp) / "extracted"
        extracted.mkdir()
        if url.endswith(".zip"):
            with zipfile.ZipFile(archive) as zipped:
                zipped.extractall(extracted)
        else:
            with tarfile.open(archive) as tar:
                tar.extractall(extracted, filter="data")
        if not (extracted / executable).is_file():
            raise RuntimeError(f"{name} 发行包缺少可执行文件")
        extracted.rename(target)
    return target


def ensure_dependencies(stamp, inputs, required, command, cwd, env):
    fingerprint = hashlib.sha256()
    fingerprint.update(sys.version.encode())
    fingerprint.update(NODE.encode())
    for path in inputs:
        fingerprint.update(path.read_bytes())
    expected = fingerprint.hexdigest()
    if all(path.is_file() for path in required) and stamp.is_file() and stamp.read_text() == expected:
        return
    stamp.unlink(missing_ok=True)
    subprocess.run(command, cwd=cwd, env=env, check=True)
    if not all(path.is_file() for path in required):
        raise RuntimeError(f"依赖安装不完整：{stamp.name}")
    stamp.write_text(expected, encoding="ascii")


def prepare(root, cache, env):
    import platform
    windows = os.name == "nt"
    arch = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}[platform.machine().lower()]
    system = "win" if windows else "linux"
    key = f"{system}-{arch}"
    node_digest, leak_digest = DIGESTS[key]
    dist = f"node-v{NODE}-{key}"
    node_bin = Path(dist) if windows else Path(dist, "bin")
    node_url = f"https://nodejs.org/dist/v{NODE}/{dist}" + (".zip" if windows else ".tar.xz")
    node = install_archive(cache, "node", node_url, node_digest, node_bin / ("node.exe" if windows else "node"))
    leak_os = "windows" if windows else "linux"
    archive = f"gitleaks_{GITLEAKS}_{leak_os}_{arch}" + (".zip" if windows else ".tar.gz")
    leak_url = f"https://github.com/gitleaks/gitleaks/releases/download/v{GITLEAKS}/{archive}"
    leaks = install_archive(cache, "gitleaks", leak_url, leak_digest, "gitleaks.exe" if windows else "gitleaks")

    venv = cache / f"venv-{platform.python_version()}"
    bindir = venv / ("Scripts" if windows else "bin")
    python = bindir / ("python.exe" if windows else "python")
    if not python.is_file():
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    js_tools = root / "tools/startup-npm"
    cli_bin = js_tools / "node_modules/.bin"
    env = {**env, "PATH": os.pathsep.join(map(str, [bindir, node / node_bin, leaks, cli_bin, env["PATH"]])),
           "VIRTUAL_ENV": str(venv), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    requirements = [root / f"{part}/requirements.txt" for part in ("tests", "backend", "companion")]
    ensure_dependencies(venv / "requirements.stamp", requirements, [bindir / ("pytest.exe" if windows else "pytest")],
                        [python, "-m", "pip", "install", "-r", requirements[0]], root, env)
    npm = node / node_bin / ("npm.cmd" if windows else "npm")
    for project, tool in [(js_tools, "openspec"), (root / "frontend", "vitest")]:
        manifest = project / "package-lock.json"
        ensure_dependencies(project / "node_modules/.paperclaw.stamp", [manifest, project / "package.json"],
                            [project / "node_modules/.bin" / (tool + ".cmd" if windows else tool)],
                            [npm, "ci", "--no-audit", "--no-fund"], project, env)
    print(f"Python {platform.python_version()} ({python}), Node {NODE}, Gitleaks {GITLEAKS}", flush=True)
    return python, env
