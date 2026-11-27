"""使用固定版本及官方校验和的 actionlint 检查工作流，不修改全局工具。"""

import hashlib
import io
import os
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

from setup_godot import reject_links

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.7.7"
ARCHIVES = {
    "windows": ("zip", "7f12f1801bca3d480d67aaf7774f4c2a6359a3ca8eebe382c95c10c9704aa731"),
    "linux": ("tar.gz", "023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757"),
}


def main():
    platform = "windows" if os.name == "nt" else "linux"
    suffix, expected = ARCHIVES[platform]
    folder = ROOT / ".work/actionlint"
    reject_links(folder)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"actionlint_{VERSION}_{platform}_amd64.{suffix}"
    archive = folder / name
    reject_links(archive)
    if not archive.exists():
        data = urllib.request.urlopen(f"https://github.com/rhysd/actionlint/releases/download/v{VERSION}/{name}", timeout=60).read()
    else:
        data = archive.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("actionlint 官方归档校验和不符")
    archive.write_bytes(data)
    binary = folder / ("actionlint.exe" if platform == "windows" else "actionlint")
    reject_links(binary)
    if suffix == "zip":
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            binary.write_bytes(zf.read(binary.name))
    else:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
            stream = tf.extractfile("actionlint")
            if stream is None:
                raise ValueError("归档缺少 actionlint")
            binary.write_bytes(stream.read())
    binary.chmod(binary.stat().st_mode | 0o111)
    return subprocess.call([str(binary), "-shellcheck=", "-pyflakes=", *map(str, sorted((ROOT / ".github/workflows").glob("*.yml")))], cwd=ROOT)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, zipfile.BadZipFile, tarfile.TarError) as error:
        print(f"工作流校验受阻：{error}", file=sys.stderr)
        sys.exit(2)
