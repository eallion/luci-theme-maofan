"""Fork-only packaging overlay.

Upstream package files are never edited in the repository.  During APK
packaging this module copies files from overlay/<package>/ over the staged
package tree and applies the small value replacements below.
"""

from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
OVERLAY_DIR = ROOT / "overlay"

PATCHES = {'luci-app-maofan': {'www/luci-static/resources/maofan/dashboard.js': [('\t\tvar ver = '
                                                                        'String(raw.version || '
                                                                        'raw.tag_name || '
                                                                        "'').trim().replace(/^v/i, "
                                                                        "'');\n",
                                                                        '\t\tvar ver = '
                                                                        'String(raw.version || '
                                                                        'raw.tag_name || '
                                                                        "'').trim().replace(/^v/i, "
                                                                        "'').replace(/-r\\d+$/i, "
                                                                        "'');\n"),
                                                                       ("\t\t\t['bing', '必应每日 4K "
                                                                        "风景（默认）'],\n",
                                                                        "\t\t\t['bing', '必应每日 4K "
                                                                        "风景（联网）'],\n"),
                                                                       ('\t\t\t\tvar updUrl = '
                                                                        '(latest && latest.update '
                                                                        '&& latest.update.url) || '
                                                                        "'https://mao.fan/openwrt/theme/latest.json';\n",
                                                                        '\t\t\t\tvar updUrl = '
                                                                        '(latest && latest.update '
                                                                        '&& latest.update.url) || '
                                                                        "'https://api.github.com/repos/eallion/luci-theme-maofan/releases/latest';\n"),
                                                                       ('\t\t\tvar wm = '
                                                                        'st.wallpaper_mode || '
                                                                        "'bing';\n",
                                                                        '\t\t\tvar wm = '
                                                                        'st.wallpaper_mode || '
                                                                        "'local';\n"),
                                                                       ('\t\t\twpSelect.value = '
                                                                        "(wm === 'local' || wm === "
                                                                        "'gradient') ? wm : "
                                                                        "'bing';\n",
                                                                        '\t\t\twpSelect.value = '
                                                                        "(wm === 'local' || wm === "
                                                                        "'gradient' || wm === "
                                                                        "'bing') ? wm : "
                                                                        "'local';\n"),
                                                                       ('\t\t\tupdCheck.checked = '
                                                                        'st.update_check !== '
                                                                        'false;\n',
                                                                        '\t\t\tupdCheck.checked = '
                                                                        'st.update_check === '
                                                                        'true;\n'),
                                                                       ('\t\t\t\t\twallpaper_mode: '
                                                                        'wpSelect.value || '
                                                                        "'bing',\n",
                                                                        '\t\t\t\t\twallpaper_mode: '
                                                                        'wpSelect.value || '
                                                                        "'local',\n")],
                     'www/luci-static/resources/view/maofan/overview.js': [('\t\t\t\t\t'
                                                                            'opts.wallpaper_mode '
                                                                            '!= null ? '
                                                                            'String(opts.wallpaper_mode) '
                                                                            ": 'bing',\n",
                                                                            '\t\t\t\t\t'
                                                                            'opts.wallpaper_mode '
                                                                            '!= null ? '
                                                                            'String(opts.wallpaper_mode) '
                                                                            ": 'local',\n"),
                                                                           ('\t\t\t\t\t'
                                                                            'opts.update_check !== '
                                                                            'false\n',
                                                                            '\t\t\t\t\t'
                                                                            'opts.update_check === '
                                                                            'true\n')]},
 'luci-theme-maofan': {'usr/share/ucode/luci/template/themes/maofan/sysauth.ut': [('\tconst '
                                                                                   'wp_mode = '
                                                                                   "lc(trim(uci.get('maofan', "
                                                                                   "'main', "
                                                                                   "'wallpaper_mode') "
                                                                                   "?? 'bing'));\n",
                                                                                   '\tconst '
                                                                                   'wp_mode = '
                                                                                   "lc(trim(uci.get('maofan', "
                                                                                   "'main', "
                                                                                   "'wallpaper_mode') "
                                                                                   '?? '
                                                                                   "'local'));\n")]},
 'maofan-data': {'usr/libexec/maofan-upgrade.sh': [('REPO="huladabang/luci-theme-maofan"\n',
                                                    'REPO="eallion/luci-theme-maofan"\n'),
                                                   ('# Strictly fetches official GitHub Release '
                                                    'assets with mandatory SHA-256 verification.\n',
                                                    '# Strictly fetches this repository GitHub '
                                                    'Release assets with mandatory SHA-256 '
                                                    'verification.\n'),
                                                   ('META_URL="https://mao.fan/openwrt/theme/latest.json"\n',
                                                    ''),
                                                   ('write_state "running" 2 22 "正在检测官方最新版本…" ""\n',
                                                    'write_state "running" 2 22 "正在检测最新版本…" ""\n'),
                                                   ('\traw_meta="$(fetch_text "$META_URL" 8 || '
                                                    'true)"\n',
                                                    '\traw_api="$(fetch_text "$API_URL" 8 || '
                                                    'true)"\n'),
                                                   ('\tTARGET_VER="$(printf \'%s\' "$raw_meta" | '
                                                    'sed -n '
                                                    '\'s/.*"version"[[:space:]]*:[[:space:]]*"v\\{0,1\\}\\([0-9][0-9]*\\.[0-9][0-9]*\\.[0-9][0-9]*\\)".*/\\1/p\' '
                                                    '| head -n 1)"\n',
                                                    '\tTARGET_VER="$(printf \'%s\' "$raw_api" | '
                                                    'sed -n '
                                                    '\'s/.*"tag_name"[[:space:]]*:[[:space:]]*"v\\{0,1\\}\\([0-9][0-9]*\\.[0-9][0-9]*\\.[0-9][0-9]*\\)".*/\\1/p\' '
                                                    '| head -n 1)"\n'),
                                                   ('\tfail "无法获取官方最新版本号，请检查路由器外网连接"\n',
                                                    '\tfail "无法获取最新版本号，请检查路由器外网连接"\n'),
                                                   ('TAG_VER="v${TARGET_VER}"\n',
                                                    'TAG_VER="v${PKG_VER}"\n'),
                                                   ('CDN_BASE="https://mao.fan/openwrt/theme/releases/${TAG_VER}"\n',
                                                    ''),
                                                   ('\t\tmaofan)  printf \'%s/%s\' "$CDN_BASE" '
                                                    '"$fname" ;;\n',
                                                    ''),
                                                   ("\t\tmaofan)  printf 'mao.fan CDN' ;;\n", ''),
                                                   ('\t\tbase_order="maofan ghproxy direct"\n',
                                                    '\t\tbase_order="ghproxy direct"\n'),
                                                   ('\t\tbase_order="direct maofan ghproxy"\n',
                                                    '\t\tbase_order="direct ghproxy"\n'),
                                                   ('PKG1="maofan-data_${PKG_VER}_all.ipk"\n',
                                                    'PKG1="maofan-data-${PKG_VER}.apk"\n'),
                                                   ('PKG2="luci-app-maofan_${PKG_VER}_all.ipk"\n',
                                                    'PKG2="luci-app-maofan-${PKG_VER}.apk"\n'),
                                                   ('PKG3="luci-theme-maofan_${PKG_VER}_all.ipk"\n',
                                                    'PKG3="luci-theme-maofan-${PKG_VER}.apk"\n'
                                                    '\tPUBKEY="maofan-apk.pub"\n'),
                                                   ('download_asset "$PKG3" || fail "下载 ${PKG3} '
                                                    '失败，请切换加速镜像开关或检查网络后重试"\n',
                                                    'download_asset "$PKG3" || fail "下载 ${PKG3} '
                                                    '失败，请切换加速镜像开关或检查网络后重试"\n'
                                                    '\tlog_line "下载 ${PUBKEY}…"\n'
                                                    '\tdownload_asset "$PUBKEY" || fail "下载 '
                                                    '${PUBKEY} 失败，请检查网络后重试"\n'),
                                                   ('\t\ttar -tzf "$TMP_DIR/$f" 2>/dev/null | grep '
                                                    '-q \'data.tar.gz\' || fail "${f} 归档校验失败"\n',
                                                    '\t\t[ -s "$TMP_DIR/$f" ] || fail "${f} '
                                                    '校验失败"\n'),
                                                   ('\tlog_line "系统未内置 sha256sum，已通过 tar '
                                                    '归档完整性检查"\n',
                                                    '\tlog_line "系统未内置 sha256sum，已检查文件非空"\n'),
                                                   ('install_via_unpack() {\n'
                                                    '\tlog_line "以兼容解包模式安装三件套（${PKG_MGR}）…"\n'
                                                    '\tmkdir -p /etc/maofan "$TMP_DIR/unpack"\n'
                                                    '\thad_cfg=0\n'
                                                    '\t[ -f /etc/config/maofan ] && had_cfg=1\n'
                                                    '\t[ "$had_cfg" -eq 1 ] && cp -p '
                                                    '/etc/config/maofan "$TMP_DIR/maofan.cfg.bak"\n'
                                                    '\n'
                                                    '\t: > "$TMP_DIR/manifest.raw"\n'
                                                    '\tfor pkgfile in "$PKG1" "$PKG2" "$PKG3"; do\n'
                                                    '\t\tpdir="$TMP_DIR/unpack/${pkgfile%.ipk}"\n'
                                                    '\t\tmkdir -p "$pdir"\n'
                                                    '\t\ttar -xzf "$TMP_DIR/$pkgfile" -C "$pdir" '
                                                    '|| fail "解包 ${pkgfile} 失败"\n'
                                                    '\t\t[ -f "$pdir/data.tar.gz" ] || fail '
                                                    '"${pkgfile} 缺少 data.tar.gz"\n'
                                                    '\t\ttar -tzf "$pdir/data.tar.gz" | sed -n '
                                                    '\'s:^\\./:/:p\' >> "$TMP_DIR/manifest.raw" || '
                                                    'true\n'
                                                    '\t\ttar -xzf "$pdir/data.tar.gz" -C / || fail '
                                                    '"释放 ${pkgfile} 失败"\n'
                                                    '\tdone\n'
                                                    '\n'
                                                    '\tif [ "$had_cfg" -eq 1 ]; then\n'
                                                    '\t\tmv -f "$TMP_DIR/maofan.cfg.bak" '
                                                    '/etc/config/maofan\n'
                                                    '\tfi\n'
                                                    '\n'
                                                    '\t: > "$TMP_DIR/manifest.new"\n'
                                                    '\twhile IFS= read -r fpath; do\n'
                                                    '\t\t[ -n "$fpath" ] || continue\n'
                                                    '\t\tif [ -f "$fpath" ] || [ -L "$fpath" ]; '
                                                    'then\n'
                                                    '\t\t\tprintf \'%s\\n\' "$fpath" >> '
                                                    '"$TMP_DIR/manifest.new"\n'
                                                    '\t\tfi\n'
                                                    '\tdone < "$TMP_DIR/manifest.raw"\n'
                                                    '\tsort -u "$TMP_DIR/manifest.new" > '
                                                    '"$MANIFEST_FILE"\n'
                                                    '\n'
                                                    '\t[ -x /etc/uci-defaults/30-luci-theme-maofan '
                                                    '] && /etc/uci-defaults/30-luci-theme-maofan '
                                                    '>/dev/null 2>&1 || true\n'
                                                    '\t[ -f /lib/apk/db/installed ] && touch '
                                                    '/lib/apk/db/installed 2>/dev/null || true\n'
                                                    '\t[ -f /usr/lib/opkg/status ] && touch '
                                                    '/usr/lib/opkg/status 2>/dev/null || true\n'
                                                    '}\n'
                                                    '\n'
                                                    'if [ "$PKG_MGR" = "opkg" ]; then\n'
                                                    '\tlog_line "正在通过 opkg 安装更新包…"\n'
                                                    '\tif opkg install "$TMP_DIR/$PKG1" '
                                                    '"$TMP_DIR/$PKG2" "$TMP_DIR/$PKG3" >> '
                                                    '"$LOG_FILE" 2>&1; then\n'
                                                    '\t\tlog_line "opkg 安装完成"\n'
                                                    '\telif opkg install --nodeps "$TMP_DIR/$PKG1" '
                                                    '"$TMP_DIR/$PKG2" "$TMP_DIR/$PKG3" >> '
                                                    '"$LOG_FILE" 2>&1; then\n'
                                                    '\t\tlog_line "opkg --nodeps 安装完成"\n'
                                                    '\telse\n'
                                                    '\t\tlog_line "opkg 安装受限，自动切换通用兼容解包模式…"\n'
                                                    '\t\tinstall_via_unpack\n'
                                                    '\tfi\n'
                                                    'else\n'
                                                    '\tinstall_via_unpack\n'
                                                    'fi\n'
                                                    '\n',
                                                    'if [ "$PKG_MGR" != "apk" ]; then\n'
                                                    '\tfail "当前在线升级仅支持 apk（OpenWrt 25.12+）"\n'
                                                    'fi\n'
                                                    '\n'
                                                    'log_line "正在通过 apk 安装更新包…"\n'
                                                    'mkdir -p /etc/apk/keys\n'
                                                    'cp -f "$TMP_DIR/$PUBKEY" '
                                                    '/etc/apk/keys/maofan-apk.pub || fail "安装 APK '
                                                    '公钥失败"\n'
                                                    'apk add "$TMP_DIR/$PKG1" "$TMP_DIR/$PKG2" '
                                                    '"$TMP_DIR/$PKG3" >> "$LOG_FILE" 2>&1 || fail '
                                                    '"apk 安装失败，请查看日志"\n'
                                                    '\n')],
                 'usr/share/maofan/collector.uc': [("let auto_nat = (cfg.get('maofan', 'main', "
                                                    "'auto_nat') ?? '1') != '0';\n",
                                                    "let auto_nat = (cfg.get('maofan', 'main', "
                                                    "'auto_nat') ?? '0') != '0';\n"),
                                                   ('let wallpaper_mode = '
                                                    "lc(trim(cfg.get('maofan', 'main', "
                                                    "'wallpaper_mode') ?? 'bing'));\n",
                                                    'let wallpaper_mode = '
                                                    "lc(trim(cfg.get('maofan', 'main', "
                                                    "'wallpaper_mode') ?? 'local'));\n")],
                 'usr/share/maofan/config_backup.uc': [("\tlet wallpaper_mode = lc(trim('' + "
                                                        "(cfg.get('maofan', 'main', "
                                                        "'wallpaper_mode') ?? 'bing')));\n",
                                                        "\tlet wallpaper_mode = lc(trim('' + "
                                                        "(cfg.get('maofan', 'main', "
                                                        "'wallpaper_mode') ?? 'local')));\n"),
                                                       ("\tlet update_check = (cfg.get('maofan', "
                                                        "'main', 'update_check') ?? '1') != '0';\n",
                                                        "\tlet update_check = (cfg.get('maofan', "
                                                        "'main', 'update_check') ?? '0') != "
                                                        "'0';\n"),
                                                       ('\t\twallpaper_mode: (wallpaper_mode == '
                                                        "'local' || wallpaper_mode == 'gradient') "
                                                        "? wallpaper_mode : 'bing',\n",
                                                        '\t\twallpaper_mode: (wallpaper_mode == '
                                                        "'local' || wallpaper_mode == 'gradient' "
                                                        "|| wallpaper_mode == 'bing') ? "
                                                        "wallpaper_mode : 'local',\n"),
                                                       ("\t\tlet prev_wp = lc(trim('' + "
                                                        "(cfg.get('maofan', 'main', "
                                                        "'wallpaper_mode') ?? 'bing')));\n",
                                                        "\t\tlet prev_wp = lc(trim('' + "
                                                        "(cfg.get('maofan', 'main', "
                                                        "'wallpaper_mode') ?? 'local')));\n")],
                 'usr/share/maofan/settings_save.uc': [("let wp_mode = lc(trim('' + "
                                                        "(req.wallpaper_mode ?? 'bing')));\n",
                                                        "let wp_mode = lc(trim('' + "
                                                        "(req.wallpaper_mode ?? 'local')));\n"),
                                                       ("\twp_mode = 'bing';\n",
                                                        "\twp_mode = 'local';\n"),
                                                       ('let upd_val = (req.update_check === false '
                                                        '|| req.update_check === 0 || '
                                                        "req.update_check === '0') ? '0' : '1';\n",
                                                        'let upd_val = (req.update_check === true '
                                                        '|| req.update_check === 1 || '
                                                        "req.update_check === '1') ? '1' : '0';\n"),
                                                       ("let prev_wp = lc(trim('' + "
                                                        "(cfg.get('maofan', 'main', "
                                                        "'wallpaper_mode') ?? 'bing')));\n",
                                                        "let prev_wp = lc(trim('' + "
                                                        "(cfg.get('maofan', 'main', "
                                                        "'wallpaper_mode') ?? 'local')));\n")],
                 'usr/share/maofan/snapshot.uc': [("\t\tenabled: (cfg.get('maofan', 'main', "
                                                   "'update_check') ?? '1') != '0',\n",
                                                   "\t\tenabled: (cfg.get('maofan', 'main', "
                                                   "'update_check') ?? '0') != '0',\n"),
                                                  ("\t\turl: trim(cfg.get('maofan', 'main', "
                                                   "'update_url') ?? '') || "
                                                   "'https://mao.fan/openwrt/theme/latest.json'\n",
                                                   "\t\turl: trim(cfg.get('maofan', 'main', "
                                                   "'update_url') ?? '') || "
                                                   "'https://api.github.com/repos/eallion/luci-theme-maofan/releases/latest'\n"),
                                                  ("\t\twallpaper_mode: lc(trim('' + "
                                                   "(cfg.get('maofan', 'main', 'wallpaper_mode') "
                                                   "?? 'bing'))) || 'bing',\n",
                                                   "\t\twallpaper_mode: lc(trim('' + "
                                                   "(cfg.get('maofan', 'main', 'wallpaper_mode') "
                                                   "?? 'local'))) || 'local',\n"),
                                                  ("\t\tupdate_check: (cfg.get('maofan', 'main', "
                                                   "'update_check') ?? '1') != '0',\n",
                                                   "\t\tupdate_check: (cfg.get('maofan', 'main', "
                                                   "'update_check') ?? '0') != '0',\n")]}}

def is_executable(rel: str) -> bool:
    path = "/" + rel.lstrip("/")
    return (
        "/rpcd/maofan" in path
        or "/libexec/maofan-run" in path
        or "/libexec/maofan-upgrade.sh" in path
        or "uci-defaults/" in path
        or "etc/init.d/" in path
    )


def overlay_files(package: str) -> dict[str, bytes]:
    base = OVERLAY_DIR / package
    if not base.is_dir():
        return {}
    files = {}
    for path in sorted(base.rglob("*")):
        if path.is_file():
            files[path.relative_to(base).as_posix()] = path.read_bytes()
    return files


def _apply_patches(package: str, rel: str, data: bytes) -> bytes:
    text = data.decode("utf-8")
    for old, new in PATCHES.get(package, {}).get(rel, []):
        count = text.count(old)
        if count != 1:
            raise SystemExit(
                f"overlay patch mismatch: {package}/{rel}: expected 1 match, got {count} for {old[:100]!r}"
            )
        text = text.replace(old, new, 1)
    return text.encode("utf-8")


def apply_map(package: str, files: dict[str, tuple[bytes, int]]) -> None:
    for rel, data in overlay_files(package).items():
        files[rel] = (data, 0o755 if is_executable(rel) else 0o644)
    for rel in PATCHES.get(package, {}):
        if rel not in files:
            raise SystemExit(f"overlay patch target missing: {package}/{rel}")
        data, mode = files[rel]
        files[rel] = (_apply_patches(package, rel, data), mode)


def apply_tree(package: str, stage: Path) -> None:
    base = OVERLAY_DIR / package
    if base.is_dir():
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            dest = stage / path.relative_to(base)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)
    for rel in PATCHES.get(package, {}):
        path = stage / rel
        if not path.is_file():
            raise SystemExit(f"overlay patch target missing: {package}/{rel}")
        data = path.read_bytes()
        path.write_bytes(_apply_patches(package, rel, data))
