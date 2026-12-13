#!/usr/bin/env python3
"""Build OpenWrt 25.12+ (apk v3) packages for MaoFan.

The repository has no OpenWrt SDK dependency: apk-tools' ``mkpkg`` is able to
produce the same APK v3 package layout OpenWrt uses.  This script stages the
file trees defined by ``packages/*/Makefile`` and reproduces the OpenWrt
package metadata that matters at runtime:

  * /lib/apk/packages/<pkg>.list                 (used by /lib/functions.sh)
  * /lib/apk/packages/<pkg>.conffiles            (config preservation)
  * /lib/apk/packages/<pkg>.conffiles_static
  * post-install / post-upgrade / pre-deinstall / post-deinstall wrappers

Usage:
    python3 scripts/build-apk.py --apk /path/to/apk.static --out release-assets \
        --sign-key private.pem --verify-key public.pem
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/huladabang/luci-theme-maofan"
LICENSE = "Apache-2.0"
MAINTAINER = "huladabang <47854242+huladabang@users.noreply.github.com>"

# `htdocs` is installed as /www, `ucode/template` as
# /usr/share/ucode/luci/template; `root` is installed as-is.
TREES = {
	"maofan-data": [("root", "")],
	"luci-app-maofan": [("root", ""), ("htdocs", "www")],
	"luci-theme-maofan": [
		("root", ""),
		("htdocs", "www"),
		("ucode/template", "usr/share/ucode/luci/template"),
	],
}

PACKAGES = {
	"maofan-data": {
		"description": "MaoFan OpenWrt telemetry collector, STUN NAT probe and static IP backend",
		"depends": ["ucode", "ucode-mod-fs", "ucode-mod-ubus", "ucode-mod-uci", "rpcd"],
		"conffiles": ["/etc/config/maofan"],
	},
	"luci-app-maofan": {
		"description": "MaoFan OpenWrt modern home network dashboard for LuCI",
		"depends": ["luci-base", "maofan-data"],
	},
	"luci-theme-maofan": {
		"description": "MaoFan modern minimalist LuCI theme for OpenWrt 23.05 / 24.10 / 25.12+",
		"depends": ["luci-base"],
	},
}

# Files that must be executable inside the package (the same rule used by
# scripts/build-ipk.py).
EXECUTABLE_MARKERS = (
	"etc/init.d/",
	"etc/uci-defaults/",
	"usr/libexec/rpcd/maofan",
	"usr/libexec/maofan-run",
	"usr/libexec/maofan-upgrade.sh",
)

POST_CACHE_RELOAD = """\
[ -n "${IPKG_INSTROOT}" ] || {
	rm -rf /tmp/luci-indexcache* /tmp/luci-modulecache
	/etc/init.d/rpcd reload >/dev/null 2>&1 || true
}
"""

POST_DEINSTALL_THEME = """\
#!/bin/sh
[ -n "${IPKG_INSTROOT}" ] && exit 0
uci -q delete luci.themes.Maofan
if [ "$(uci -q get luci.main.mediaurlbase)" = /luci-static/maofan ]; then
	if [ -d /www/luci-static/bootstrap ]; then
		uci set luci.main.mediaurlbase=/luci-static/bootstrap
	elif [ -d /www/luci-static/argon ]; then
		uci set luci.main.mediaurlbase=/luci-static/argon
	fi
fi
uci commit luci
"""


def die(message: str):
	print(f"build-apk: {message}", file=sys.stderr)
	raise SystemExit(1)


def package_version() -> str:
	versions = set()
	releases = set()
	for makefile in sorted((ROOT / "packages").glob("*/Makefile")):
		text = makefile.read_text(encoding="utf-8")
		match = re.search(r"^PKG_VERSION:=(.+)$", text, re.MULTILINE)
		if not match:
			continue
		versions.add(match.group(1).strip())
		match = re.search(r"^PKG_RELEASE:=(.+)$", text, re.MULTILINE)
		if not match:
			continue
		releases.add(match.group(1).strip())
	if len(versions) != 1 or len(releases) != 1:
		die(f"expected one PKG_VERSION/PKG_RELEASE across packages/*/Makefile, got {versions} / {releases}")
	return f"{versions.pop()}-r{releases.pop()}"


def is_executable(relative: Path) -> bool:
	name = "/" + relative.as_posix()
	return any(marker in name for marker in EXECUTABLE_MARKERS)


def ignore_hidden(directory: str, names: list[str]) -> set[str]:
	return {name for name in names if name.startswith(".")}


def stage_package(package: str, stage: Path) -> None:
	source = ROOT / "packages" / package
	for folder, prefix in TREES[package]:
		src = source / folder
		if not src.is_dir():
			continue
		dest = stage / prefix if prefix else stage
		dest.mkdir(parents=True, exist_ok=True)
		shutil.copytree(src, dest, dirs_exist_ok=True, symlinks=True, ignore=ignore_hidden)

	for path in stage.rglob("*"):
		if path.is_symlink():
			continue
		if path.is_dir():
			path.chmod(0o755)
		elif path.is_file():
			path.chmod(0o755 if is_executable(path.relative_to(stage)) else 0o644)
		else:
			die(f"unsupported file type in {package}: {path}")
	stage.chmod(0o755)


def write_apk_metadata(package: str, stage: Path, info: dict) -> None:
	# Generate the file list first: OpenWrt excludes the list itself and the
	# conffiles metadata from it, exactly like include/package-pack.mk.
	payload = sorted(
		"/" + path.relative_to(stage).as_posix()
		for path in stage.rglob("*")
		if path.is_file() or path.is_symlink()
	)
	meta = stage / "lib/apk/packages"
	meta.mkdir(parents=True, exist_ok=True)
	(meta / f"{package}.list").write_text("\n".join(payload) + "\n", encoding="utf-8")

	conffiles = info.get("conffiles", [])
	if conffiles:
		(meta / f"{package}.conffiles").write_text(
			"\n".join(conffiles) + "\n", encoding="utf-8"
		)
		static = []
		for conffile in conffiles:
			target = stage / conffile.lstrip("/")
			if not target.is_file():
				die(f"{package}: conffile {conffile} is not present in the package")
			digest = hashlib.sha256(target.read_bytes()).hexdigest()
			static.append(f"{conffile} {digest}")
		(meta / f"{package}.conffiles_static").write_text(
			"\n".join(static) + "\n", encoding="utf-8"
		)

	# The metadata files themselves are 0644 root-owned like the rest.
	(stage / "lib").chmod(0o755)
	for path in (stage / "lib").rglob("*"):
		if path.is_dir():
			path.chmod(0o755)
		elif path.is_file():
			path.chmod(0o644)


def install_wrapper(package: str, custom: str = "") -> str:
	lines = [
		"#!/bin/sh",
		'[ "${IPKG_NO_SCRIPT}" = "1" ] && exit 0',
		'[ -s ${IPKG_INSTROOT}/lib/functions.sh ] || exit 0',
		". ${IPKG_INSTROOT}/lib/functions.sh",
		'export root="${IPKG_INSTROOT}"',
		f'export pkgname="{package}"',
		"add_group_and_user",
		"default_postinst",
	]
	if custom:
		lines.extend(custom.rstrip("\n").splitlines())
	return "\n".join(lines) + "\n"


def prerm_wrapper(package: str, custom: str = "") -> str:
	lines = [
		"#!/bin/sh",
		'[ -s ${IPKG_INSTROOT}/lib/functions.sh ] || exit 0',
		". ${IPKG_INSTROOT}/lib/functions.sh",
		'export root="${IPKG_INSTROOT}"',
		f'export pkgname="{package}"',
		"default_prerm",
	]
	if custom:
		lines.extend(custom.rstrip("\n").splitlines())
	return "\n".join(lines) + "\n"


def upgrade_wrapper(post_install: str) -> str:
	lines = post_install.splitlines()
	if not lines or lines[0] != "#!/bin/sh":
		die("internal error: post-install wrapper has no shebang")
	return "#!/bin/sh\nexport PKG_UPGRADE=1\n" + "\n".join(lines[1:]) + "\n"


def make_root_owned(path: Path) -> None:
	if os.geteuid() == 0:
		for item in (path, *path.rglob("*")):
			os.lchown(item, 0, 0)
		return
	if shutil.which("sudo") is None:
		die("root ownership of the staging tree is required; install sudo or run as root")
	result = subprocess.run(["sudo", "-n", "chown", "-Rh", "0:0", str(path)])
	if result.returncode != 0:
		die("failed to chown the staging tree to root (passwordless sudo is required)")


def build(package: str, version: str, apk: str, out: Path, stage_root: Path, sign_key: str) -> Path:
	info = PACKAGES[package]
	stage = stage_root / package
	stage_package(package, stage)
	write_apk_metadata(package, stage, info)

	scripts = stage_root / f".scripts-{package}"
	scripts.mkdir()
	custom_post = POST_CACHE_RELOAD if package in ("luci-app-maofan", "luci-theme-maofan") else ""
	post_install = install_wrapper(package, custom_post)
	custom_prerm = (
		'[ -n "${IPKG_INSTROOT}" ] || rm -f /tmp/maofan-history.json /tmp/maofan-history.json.new\n'
		if package == "maofan-data"
		else ""
	)
	prerm = prerm_wrapper(package, custom_prerm)

	(scripts / "post-install").write_text(post_install, encoding="utf-8")
	(scripts / "post-upgrade").write_text(upgrade_wrapper(post_install), encoding="utf-8")
	(scripts / "pre-deinstall").write_text(prerm, encoding="utf-8")
	if package == "luci-theme-maofan":
		(scripts / "post-deinstall").write_text(POST_DEINSTALL_THEME, encoding="utf-8")

	make_root_owned(stage)

	output = out / f"{package}-{version}.apk"
	command = [
		apk,
		"mkpkg",
		"--compat", "3.0.0_pre1",
		"--info", f"name:{package}",
		"--info", f"version:{version}",
		"--info", f"description:{info['description']}",
		"--info", "arch:noarch",
		"--info", f"license:{LICENSE}",
		"--info", f"origin:{package}",
		"--info", f"url:{URL}",
		"--info", f"maintainer:{MAINTAINER}",
		"--info", f"provides:{package}-any",
		"--info", f"depends:{' '.join(info['depends'])}",
		"--script", f"post-install:{scripts / 'post-install'}",
		"--script", f"post-upgrade:{scripts / 'post-upgrade'}",
		"--script", f"pre-deinstall:{scripts / 'pre-deinstall'}",
	]
	if package == "luci-theme-maofan":
		command += ["--script", f"post-deinstall:{scripts / 'post-deinstall'}"]
	command += ["--sign-key", sign_key]
	command += ["--files", str(stage), "--output", str(output)]
	subprocess.run(command, check=True)
	return output


def verify(package: str, version: str, apk: str, package_file: Path, stage_root: Path, verify_key: str) -> None:
	for script in (stage_root / f".scripts-{package}").iterdir():
		subprocess.run(["sh", "-n", str(script)], check=True)

	dump = subprocess.run([apk, "adbdump", str(package_file)], check=True, capture_output=True, text=True).stdout
	for needle in (f"name: {package}", f"version: {version}", "arch: noarch"):
		if needle not in dump:
			die(f"{package_file.name}: adbdump output is missing {needle!r}")
	# --keys-dir must be absolute: apk resolves it relative to its root.
	subprocess.run(
		[apk, "--keys-dir", str(Path(verify_key).resolve().parent), "verify", str(package_file)],
		check=True,
		capture_output=True,
		text=True,
	)

	extract = Path(tempfile.mkdtemp(prefix="maofan-apk-extract-"))
	try:
		subprocess.run(
			[apk, "extract", "--allow-untrusted", str(package_file)],
			cwd=extract,
			check=True,
			stdout=subprocess.DEVNULL,
			stderr=subprocess.DEVNULL,
		)
		expected = {
			"maofan-data": (
				[
					"etc/config/maofan",
					"etc/init.d/maofan-collector",
					"usr/libexec/rpcd/maofan",
					"lib/apk/packages/maofan-data.list",
					"lib/apk/packages/maofan-data.conffiles",
				],
				"etc/init.d/maofan-collector",
			),
			"luci-app-maofan": (
				[
					"www/luci-static/resources/view/maofan/overview.js",
					"usr/share/luci/menu.d/zzz-luci-app-maofan.json",
					"lib/apk/packages/luci-app-maofan.list",
				],
				None,
			),
			"luci-theme-maofan": (
				[
					"www/luci-static/maofan/cascade.css",
					"usr/share/ucode/luci/template/themes/maofan/header.ut",
					"etc/uci-defaults/30-luci-theme-maofan",
					"lib/apk/packages/luci-theme-maofan.list",
				],
				"etc/uci-defaults/30-luci-theme-maofan",
			),
		}[package]
		files, executable = expected
		for relative in files:
			if not (extract / relative).exists():
				die(f"{package_file.name}: extracted package is missing {relative}")
		if executable and not os.access(extract / executable, os.X_OK):
			die(f"{package_file.name}: {executable} is not executable")
	finally:
		shutil.rmtree(extract, ignore_errors=True)


def main() -> None:
	parser = argparse.ArgumentParser()
	parser.add_argument("--apk", default="apk", help="path to apk-tools binary (3.0+)")
	parser.add_argument("--out", default=str(ROOT / "dist-apk"), help="output directory")
	parser.add_argument("--sign-key", required=True, help="PEM private key used to sign the packages")
	parser.add_argument("--verify-key", required=True, help="PEM public key used to verify the packages")
	args = parser.parse_args()

	version = package_version()
	out = Path(args.out).resolve()
	out.mkdir(parents=True, exist_ok=True)

	stage_root = Path(tempfile.mkdtemp(prefix="maofan-apk-stage-"))
	try:
		for package in PACKAGES:
			package_file = build(package, version, args.apk, out, stage_root, args.sign_key)
			verify(package, version, args.apk, package_file, stage_root, args.verify_key)
			print(package_file)
	finally:
		try:
			shutil.rmtree(stage_root)
		except PermissionError:
			subprocess.run(["sudo", "-n", "rm", "-rf", str(stage_root)], check=False)


if __name__ == "__main__":
	main()
