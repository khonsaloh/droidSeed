#!/usr/bin/env python3
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile

DOT = chr(46)
DATA_DIR = "/sdcard/Download/droidSeed"
DEFAULT_BACKUP = f"{DATA_DIR}/full_phone_deploy.json"
DEFAULT_OBTAINIUM = f"{DATA_DIR}/obtainium_import.json"
CUSTOM_REPOS_FILE = f"{DATA_DIR}/custom_repos.json"
LOCAL_SPLITS_DIR = f"{DATA_DIR}/splits"
CACHE_DIR = os.path.expanduser("~/.cache/droid_seed")
CACHE_TTL_SECONDS = 6 * 3600
TMP_DIR = "/data/local/tmp/droid_seed"

from datetime import datetime

LOG_FILE = f"{DATA_DIR}/droid_seed.log"

def write_log(level: str, msg: str):
    try:
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 512 * 1024:
            with open(LOG_FILE, "r", encoding="utf-8", errors="ignore") as f:
                tail_lines = f.readlines()[-500:]
            with open(LOG_FILE, "w", encoding="utf-8") as f:
                f.writelines(tail_lines)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] [{level}] {msg}\n")
    except Exception:
        pass

def print_progress(current: int, total: int, label: str = ""):
    if total <= 0:
        return
    pct = int((current / total) * 100)
    filled = int((current / total) * 20)
    bar = "█" * filled + "░" * (20 - filled)
    sys.stdout.write(f"\r   [{bar}] {pct:3d}% ({current}/{total}) {label[:28]:<28}")
    sys.stdout.flush()
    if current >= total:
        sys.stdout.write("\n")

def http_get_bytes(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "DroidSeed/1.3"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()

def get_cached_or_fetch(cache_name: str, url: str, timeout: int = 35) -> bytes:
    os.makedirs(CACHE_DIR, exist_ok=True)
    cpath = os.path.join(CACHE_DIR, cache_name)
    if os.path.exists(cpath) and (time.time() - os.path.getmtime(cpath)) < CACHE_TTL_SECONDS:
        with open(cpath, "rb") as f:
            return f.read()
    data = http_get_bytes(url, timeout=timeout)
    with open(cpath, "wb") as f:
        f.write(data)
    return data

def fetch_fdroid_index(cache_name: str, base_url: str) -> dict:
    url = f"{base_url}/index-v1.jar"
    data = get_cached_or_fetch(cache_name, url, timeout=35)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        raw = json.loads(zf.read("index-v1.json").decode("utf-8"))

    apps_meta = {a["packageName"]: a.get("name", a["packageName"]) for a in raw.get("apps", [])}
    result = {}
    for pkg, versions in raw.get("packages", {}).items():
        if versions and versions[0].get("apkName"):
            v0 = versions[0]
            result[pkg] = {
                "name": apps_meta.get(pkg, pkg),
                "apk_url": f"{base_url}/{v0['apkName']}",
                "version_code": int(v0.get("versionCode", 0)),
                "sha256": v0.get("hash", "") if v0.get("hashType") == "sha256" else "",
            }
    return result

def fetch_obtainium_crowdsourced() -> dict:
    url = f"https://raw{DOT}githubusercontent{DOT}com/ImranR98/apps{DOT}obtainium{DOT}imranr{DOT}dev/main/data/apps.json"
    try:
        raw_bytes = get_cached_or_fetch("obtainium_crowd.json", url, timeout=25)
        items = json.loads(raw_bytes.decode("utf-8"))
        mapping = {}
        for item in items:
            pkg = item.get("id") or item.get("packageName")
            repo_url = item.get("url", "")
            if pkg and repo_url:
                mapping[pkg] = {"name": item.get("name", pkg), "url": repo_url}
        return mapping
    except Exception:
        return {}

def load_custom_repos() -> dict:
    if not os.path.exists(CUSTOM_REPOS_FILE):
        return {}
    try:
        with open(CUSTOM_REPOS_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        return {pkg: {"name": repo.split("/")[-1], "url": f"https://github{DOT}com/{repo}"} for pkg, repo in raw.items()}
    except Exception:
        return {}

def resolve_github_latest_asset(repo_url: str):
    if f"github{DOT}com/" not in repo_url:
        return None
    parts = repo_url.rstrip("/").split(f"github{DOT}com/")[-1].split("/")
    if len(parts) < 2:
        return None
    repo = f"{parts[0]}/{parts[1]}"
    base_gh = f"https://github{DOT}com/{repo}"
    valid_ext = (".apk", ".apkm", ".xapk", ".apks")

    # 1. Resolución web directa sin límites de API (redirección /releases/latest -> expanded_assets)
    try:
        req = urllib.request.Request(f"{base_gh}/releases/latest", headers={"User-Agent": "DroidSeed/1.7"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            final_url = resp.geturl()
        if "/releases/tag/" in final_url:
            tag = final_url.split("/releases/tag/")[-1].split("?")[0]
            exp_html = http_get_bytes(f"{base_gh}/releases/expanded_assets/{tag}", timeout=15).decode("utf-8", errors="ignore")
            links = []
            for chunk in exp_html.split('href="')[1:]:
                href = chunk.split('"')[0]
                if "/releases/download/" in href and href.lower().endswith(valid_ext):
                    full_link = href if href.startswith("http") else f"https://github{DOT}com{href}"
                    if full_link not in links:
                        links.append(full_link)
            if links:
                for link in links:
                    low = link.lower()
                    if "arm64" in low or "universal" in low:
                        return link
                return links[0]
    except Exception:
        pass

    # 2. Fallback secundario a la API REST si el repositorio usa formato no estándar
    try:
        api_url = f"https://api{DOT}github{DOT}com/repos/{repo}/releases/latest"
        data = json.loads(http_get_bytes(api_url, timeout=15).decode("utf-8"))
        assets = [a for a in data.get("assets", []) if a.get("name", "").lower().endswith(valid_ext)]
        if not assets:
            return None
        for asset in assets:
            n = asset["name"].lower()
            if "arm64" in n or "universal" in n:
                return asset["browser_download_url"]
        return assets[0]["browser_download_url"]
    except Exception:
        return None

def run_shell(cmd: str) -> str:
    if shutil.which("rish"):
        res = subprocess.run(["rish", "-c", cmd], capture_output=True, text=True)
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return res.stdout

def get_installer(pkg: str) -> str:
    out = run_shell(f"pm list packages -i {pkg}")
    if "installer=" in out:
        return out.split("installer=")[-1].strip()
    return "null"

def get_installed_versions_map(pkgs: list) -> dict:
    if not pkgs:
        return {}
    joined = " ".join(pkgs)
    cmd = f"for p in {joined}; do echo PKG:$p; dumpsys package $p | grep -m1 versionCode=; done"
    out = run_shell(cmd)
    versions = {}
    cur_pkg = None
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("PKG:"):
            cur_pkg = line[4:]
        elif cur_pkg and line.startswith("versionCode="):
            val = line.split("versionCode=")[1].split()[0]
            if val.isdigit():
                versions[cur_pkg] = int(val)
    return versions

def export_local_apk_bundle(pkg: str) -> bool:
    out = subprocess.run(["pm", "path", pkg], capture_output=True, text=True).stdout
    paths = [l.replace("package:", "").strip() for l in out.splitlines() if l.startswith("package:")]
    if not paths:
        return False
    os.makedirs(LOCAL_SPLITS_DIR, exist_ok=True)
    try:
        if len(paths) == 1 and os.path.exists(paths[0]):
            shutil.copy2(paths[0], os.path.join(LOCAL_SPLITS_DIR, f"{pkg}.apk"))
            return True
        bundle_path = os.path.join(LOCAL_SPLITS_DIR, f"{pkg}.apks")
        with zipfile.ZipFile(bundle_path, "w", zipfile.ZIP_STORED) as zf:
            for p in paths:
                if os.path.exists(p):
                    zf.write(p, os.path.basename(p))
        return True
    except Exception:
        return False

SPECIAL_APPOPS = [
    "MANAGE_EXTERNAL_STORAGE",
    "SYSTEM_ALERT_WINDOW",
    "WRITE_SETTINGS",
    "REQUEST_INSTALL_PACKAGES",
]

def get_granted_permissions_and_ops(pkgs: list) -> dict:
    if not pkgs:
        return {}
    joined = " ".join(pkgs)
    ops_str = " ".join(SPECIAL_APPOPS)
    cmd = (
        f"for p in {joined}; do "
        f"echo PKG:$p; "
        f"dumpsys package $p | grep 'granted=true'; "
        f"for op in {ops_str}; do appops get $p $op 2>/dev/null | grep -q 'allow' && echo OP:$op; done; "
        f"done"
    )
    out = run_shell(cmd)
    result = {}
    cur_pkg = None
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("PKG:"):
            cur_pkg = line[4:]
            result[cur_pkg] = {"permissions": [], "appops": []}
        elif cur_pkg and line.startswith("android.permission.") and "granted=true" in line:
            perm = line.split(":")[0].strip()
            if perm not in result[cur_pkg]["permissions"]:
                result[cur_pkg]["permissions"].append(perm)
        elif cur_pkg and line.startswith("OP:"):
            op = line[3:].strip()
            if op not in result[cur_pkg]["appops"]:
                result[cur_pkg]["appops"].append(op)
    return {k: v for k, v in result.items() if v["permissions"] or v["appops"]}

def restore_permissions_and_ops(perms_map: dict, dry_run: bool = False):
    if not perms_map:
        return
    print(f"\n=== {'[DRY-RUN] ' if dry_run else ''}FASE 2B: Clonando permisos y AppOps de {len(perms_map)} apps ===")
    if dry_run:
        total_p = sum(len(v.get("permissions", [])) for v in perms_map.values())
        total_o = sum(len(v.get("appops", [])) for v in perms_map.values())
        print(f"   Se restaurarían {total_p} permisos runtime y {total_o} permisos especiales (AppOps).")
        return
    cmds = []
    for pkg, info in perms_map.items():
        for perm in info.get("permissions", []):
            cmds.append(f"pm grant {pkg} {perm} 2>/dev/null")
        for op in info.get("appops", []):
            cmds.append(f"appops set {pkg} {op} allow 2>/dev/null")
    # Ejecutar en bloques de 40 comandos para máxima velocidad en rish
    for i in range(0, len(cmds), 40):
        batch = " ; ".join(cmds[i:i+40])
        run_shell(batch)
    write_log("INFO", f"Permisos y AppOps clonados para {len(perms_map)} apps.")
    print("   Permisos y AppOps restaurados.")

def get_battery_whitelist(user_pkgs: set) -> list:
    out = run_shell("dumpsys deviceidle whitelist")
    whitelisted = []
    for line in out.splitlines():
        parts = line.strip().split(",")
        if len(parts) >= 2 and parts[1] in user_pkgs:
            whitelisted.append(parts[1])
    return sorted(set(whitelisted))

def install_apk_or_bundle(local_path: str, pkg_id: str) -> tuple[bool, str]:
    extract_dir = f"/sdcard/Download/tmp_split_{pkg_id}"
    remote_dir = f"{TMP_DIR}/{pkg_id}"
    try:
        apk_files = []
        if local_path.lower().endswith((".apkm", ".xapk", ".apks", ".zip")):
            os.makedirs(extract_dir, exist_ok=True)
            with zipfile.ZipFile(local_path, "r") as zf:
                for member in zf.namelist():
                    if member.lower().endswith(".apk") and not member.startswith("__MACOSX"):
                        target = os.path.join(extract_dir, os.path.basename(member))
                        with zf.open(member) as src, open(target, "wb") as dst:
                            dst.write(src.read())
                        apk_files.append(target)
        else:
            apk_files = [local_path]

        if not apk_files:
            return False, "No se encontraron archivos .apk dentro del paquete"

        if len(apk_files) == 1:
            remote_apk = f"{TMP_DIR}/{pkg_id}.apk"
            cmd = f"cp '{apk_files[0]}' '{remote_apk}' && pm install -r -g '{remote_apk}' && rm -f '{remote_apk}'"
            res = subprocess.run(["rish", "-c", cmd], capture_output=True, text=True)
            ok = "Success" in res.stdout
            return ok, res.stderr.strip() or res.stdout.strip()

        total_bytes = sum(os.path.getsize(f) for f in apk_files)
        create_res = subprocess.run(
            ["rish", "-c", f"pm install-create -r -g -S {total_bytes}"],
            capture_output=True, text=True
        )
        session_id = ""
        for token in create_res.stdout.replace("[", " ").replace("]", " ").split():
            if token.isdigit():
                session_id = token
                break
        if not session_id:
            return False, f"Fallo al crear sesión split: {create_res.stderr.strip() or create_res.stdout.strip()}"

        subprocess.run(["rish", "-c", f"mkdir -p '{remote_dir}'"], check=False)
        for idx, split_path in enumerate(apk_files):
            bname = os.path.basename(split_path)
            size = os.path.getsize(split_path)
            r_split = f"{remote_dir}/{bname}"
            write_cmd = f"cp '{split_path}' '{r_split}' && pm install-write -S {size} {session_id} {idx}_{bname} '{r_split}'"
            w_res = subprocess.run(["rish", "-c", write_cmd], capture_output=True, text=True)
            if "Success" not in w_res.stdout:
                subprocess.run(["rish", "-c", f"pm install-abandon {session_id} && rm -rf '{remote_dir}'"], check=False)
                return False, f"Error escribiendo split {bname}: {w_res.stderr.strip() or w_res.stdout.strip()}"

        commit_res = subprocess.run(
            ["rish", "-c", f"pm install-commit {session_id} && rm -rf '{remote_dir}'"],
            capture_output=True, text=True
        )
        ok = "Success" in commit_res.stdout
        return ok, commit_res.stderr.strip() or commit_res.stdout.strip()
    finally:
        if os.path.exists(extract_dir):
            shutil.rmtree(extract_dir, ignore_errors=True)

os.makedirs(DATA_DIR, exist_ok=True)

def do_backup(backup_path: str, obtainium_path: str, export_local_apks: bool = False):
    print("1. Escaneando paquetes y descargando índices en paralelo (con caché de 6h)...")
    out = run_shell("pm list packages -3 -i")
    installed = []
    installers_map = {}
    for l in out.splitlines():
        if l.startswith("package:"):
            parts = l.replace("package:", "").strip().split()
            pkg = parts[0]
            inst = "null"
            for part in parts[1:]:
                if part.startswith("installer="):
                    inst = part.split("=", 1)[1]
            installed.append(pkg)
            installers_map[pkg] = inst
    installed.sort()
    if not installed:
        print("   AVISO: No se detectaron apps. En Android 14+ necesitas tener Shizuku activo y 'rish' en Termux.")
        return
    installed_set = set(installed)
    battery_unrestricted = get_battery_whitelist(installed_set)

    with ThreadPoolExecutor(max_workers=3) as pool:
        f_izzy = pool.submit(fetch_fdroid_index, "izzy_index.jar", f"https://apt{DOT}izzysoft{DOT}de/fdroid/repo")
        f_fdroid = pool.submit(fetch_fdroid_index, "fdroid_index.jar", f"https://f-droid{DOT}org/repo")
        f_crowd = pool.submit(fetch_obtainium_crowdsourced)
        izzy = f_izzy.result()
        fdroid = f_fdroid.result()
        crowd_repos = f_crowd.result()

    crowd_repos.update(load_custom_repos())

    foss_auto, play_store, other_apps, obtainium_list = [], [], [], []
    github_candidates = []

    for pkg in installed:
        installer = installers_map.get(pkg, 'null')
        if pkg in izzy:
            info = izzy[pkg]
            foss_auto.append({"package": pkg, "source": "IzzyOnDroid", **info})
            obtainium_list.append({
                "id": pkg,
                "url": f"https://apt{DOT}izzysoft{DOT}de/fdroid/index/apk/{pkg}",
                "author": "IzzyOnDroid",
                "name": info["name"],
            })
        elif pkg in fdroid:
            info = fdroid[pkg]
            foss_auto.append({"package": pkg, "source": "F-Droid", **info})
            obtainium_list.append({
                "id": pkg,
                "url": f"https://f-droid{DOT}org/packages/{pkg}/",
                "author": "F-Droid",
                "name": info["name"],
            })
        elif pkg in crowd_repos:
            github_candidates.append((pkg, installer, crowd_repos[pkg]))
        elif installer == "com.android.vending":
            play_store.append(pkg)
        else:
            exported = export_local_apk_bundle(pkg) if export_local_apks else False
            other_apps.append({"package": pkg, "installer": installer, "local_apk_exported": exported})

    if github_candidates:
        print(f"   Resolviendo {len(github_candidates)} repositorios de GitHub en paralelo...")
        with ThreadPoolExecutor(max_workers=4) as pool:
            future_map = {
                pool.submit(resolve_github_latest_asset, info["url"]): (pkg, inst, info)
                for pkg, inst, info in github_candidates
            }
            total_gh = len(future_map)
            for idx, fut in enumerate(as_completed(future_map), 1):
                pkg, inst, info = future_map[fut]
                print_progress(idx, total_gh, info["name"])
                apk_url = fut.result()
                if apk_url:
                    foss_auto.append({"package": pkg, "source": info["url"], "name": info["name"], "apk_url": apk_url, "version_code": 0, "sha256": ""})
                else:
                    exported = export_local_apk_bundle(pkg) if export_local_apks else False
                    other_apps.append({"package": pkg, "installer": inst, "repo": info["url"], "local_apk_exported": exported})
                obtainium_list.append({"id": pkg, "url": info["url"], "author": "Obtainium", "name": info["name"]})

    print("   Extrayendo permisos concedidos y AppOps especiales...")
    permissions_map = get_granted_permissions_and_ops(installed)
    foss_auto.sort(key=lambda x: x["package"])
    payload = {
        "foss_auto": foss_auto,
        "play_store": play_store,
        "other_apps": other_apps,
        "battery_unrestricted": battery_unrestricted,
        "permissions_map": permissions_map,
    }
    with open(backup_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    with open(obtainium_path, "w", encoding="utf-8") as f:
        json.dump({"apps": obtainium_list}, f, indent=2, ensure_ascii=False)

    write_log("INFO", f"BACKUP completado: {len(foss_auto)} FOSS, {len(play_store)} Play Store, {len(battery_unrestricted)} bateria, {len(other_apps)} otras")
    print("\n=== RESUMEN DEL RESPALDO ===")
    print(f"• {len(foss_auto)} apps FOSS listas (APK / Split APK + SHA-256) -> {backup_path}")
    print(f"• {len(obtainium_list)} fuentes exportadas para Obtainium -> {obtainium_path}")
    print(f"• {len(play_store)} apps de Google Play.")
    print(f"• {len(battery_unrestricted)} apps guardadas en lista blanca de batería.")
    print(f"• {len(permissions_map)} apps con permisos runtime y AppOps guardados.")
    print(f"• {len(other_apps)} apps locales / otras fuentes.")

def download_and_verify(app: dict) -> str:
    pkg = app["package"]
    url = app["apk_url"]
    expected_sha = app.get("sha256", "")
    ext = ".apkm" if url.lower().endswith((".apkm", ".xapk", ".apks")) else ".apk"
    local_file = f"/sdcard/Download/tmp_{pkg}{ext}"
    apk_bytes = http_get_bytes(url, timeout=60)
    if expected_sha:
        actual_sha = hashlib.sha256(apk_bytes).hexdigest()
        if actual_sha.lower() != expected_sha.lower():
            raise ValueError(f"SHA-256 no coincide ({actual_sha[:12]} != {expected_sha[:12]})")
    with open(local_file, "wb") as out_f:
        out_f.write(apk_bytes)
    return local_file

def check_url_head(url: str) -> tuple[bool, str]:
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "DroidSeed/1.5"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            size = resp.headers.get("Content-Length")
            mb = f"{int(size)/(1024*1024):.1f} MB" if size and size.isdigit() else "tamaño desconocido"
            return (200 <= resp.status < 400), f"HTTP {resp.status} ({mb})"
    except Exception as e:
        return False, str(e)

def do_restore(backup_path: str, dry_run: bool = False):
    if not os.path.exists(backup_path):
        print(f"Error: No se encuentra {backup_path}. Ejecuta primero --backup.")
        sys.exit(1)

    with open(backup_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    all_foss = data.get("foss_auto", [])
    installed_vc_map = get_installed_versions_map([a["package"] for a in all_foss])
    foss_to_install = []
    skipped = 0
    for app in all_foss:
        target_vc = int(app.get("version_code", 0))
        current_vc = installed_vc_map.get(app["package"], -1)
        if target_vc > 0 and current_vc >= target_vc:
            skipped += 1
        else:
            foss_to_install.append(app)

    mode_tag = "[DRY-RUN / SIMULACIÓN] " if dry_run else ""
    rish_ok = "uid=2000" in run_shell("id")
    print(f"{mode_tag}Estado Shizuku (rish): {'ACTIVO (shell)' if rish_ok else 'INACTIVO (necesario para instalar)'}")
    write_log("INFO", f"{mode_tag}RESTORE iniciado: {len(foss_to_install)} pendientes, {skipped} omitidas")
    print(f"=== {mode_tag}FASE 1: {len(foss_to_install)} apps FOSS a instalar ({skipped} ya actualizadas omitidas) ===")

    if dry_run:
        if foss_to_install:
            print("   Verificando disponibilidad en vivo de URLs (HTTP HEAD en paralelo)...")
            with ThreadPoolExecutor(max_workers=4) as pool:
                futs = {pool.submit(check_url_head, app["apk_url"]): app for app in foss_to_install}
                total_dry = len(futs)
                results_dry = []
                for idx, fut in enumerate(as_completed(futs), 1):
                    app = futs[fut]
                    ok, info = fut.result()
                    print_progress(idx, total_dry, app["name"])
                    results_dry.append((ok, app["name"], info))
                for ok, name, info in results_dry:
                    print(f"   • {'OK' if ok else 'FALLO'} | {name} -> {info}")
        wl = data.get("battery_unrestricted", [])
        pl = data.get("play_store", [])
        print(f"=== {mode_tag}FASE 2: {len(wl)} apps se añadirían a batería 'Sin restricciones' ===")
        restore_permissions_and_ops(data.get("permissions_map", {}), dry_run=True)
        print(f"=== {mode_tag}FASE 3: {len(pl)} apps de Google Play se abrirían en cola ===")
        print("\nSimulación completada sin realizar cambios en el sistema.")
        return

    subprocess.run(["rish", "-c", f"mkdir -p {TMP_DIR}"], check=False)

    if foss_to_install:
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = {pool.submit(download_and_verify, app): app for app in foss_to_install}
            total_ins = len(futures)
            errors_ins = []
            for idx, fut in enumerate(as_completed(futures), 1):
                app = futures[fut]
                pkg, name = app["package"], app["name"]
                print_progress(idx, total_ins, f"Instalando {name}")
                local_file = None
                try:
                    local_file = fut.result()
                    ok, msg = install_apk_or_bundle(local_file, pkg)
                    if ok:
                        write_log("OK", f"Instalada {name} ({pkg})")
                    else:
                        write_log("WARN", f"Fallo instalando {name} ({pkg}): {msg}")
                        errors_ins.append(f"{name}: {msg}")
                except Exception as e:
                    write_log("ERROR", f"Excepcion en {name} ({pkg}): {e}")
                    errors_ins.append(f"{name}: {e}")
                finally:
                    if local_file and os.path.exists(local_file):
                        os.remove(local_file)
            if errors_ins:
                print("   Avisos/Errores durante la instalación:")
                for err in errors_ins:
                    print(f"   • {err}")

    if os.path.isdir(LOCAL_SPLITS_DIR):
        bundles = [
            os.path.join(LOCAL_SPLITS_DIR, fn)
            for fn in sorted(os.listdir(LOCAL_SPLITS_DIR))
            if fn.lower().endswith((".apk", ".apkm", ".xapk", ".apks"))
        ]
        if bundles:
            print(f"\n=== FASE 1B: Instalando {len(bundles)} paquetes locales / Split APKs ===")
            for idx, bpath in enumerate(bundles, 1):
                bname = os.path.basename(bpath)
                print_progress(idx, len(bundles), bname)
                ok, msg = install_apk_or_bundle(bpath, f"local_{idx}")
                if not ok:
                    print(f"   • Aviso en {bname}: {msg}")

    subprocess.run(["rish", "-c", f"rm -rf {TMP_DIR}"], check=False)

    whitelist = data.get("battery_unrestricted", [])
    if whitelist:
        print(f"\n=== FASE 2: Restaurando 'Sin restricciones' de batería en {len(whitelist)} apps ===")
        for idx, pkg in enumerate(whitelist, 1):
            print_progress(idx, len(whitelist), pkg)
            subprocess.run(["rish", "-c", f"cmd deviceidle whitelist +{pkg}"], capture_output=True)
    restore_permissions_and_ops(data.get("permissions_map", {}), dry_run=False)

    play = data.get("play_store", [])
    if play:
        print(f"\n=== FASE 3: {len(play)} apps de Google Play ===")
        ans = input("¿Abrir cada ficha en Google Play en cola para pulsar Instalar? (s/n): ").strip().lower()
        if ans == "s":
            for idx, pkg in enumerate(play, 1):
                print(f"[{idx}/{len(play)}] Abriendo Play Store para {pkg}...")
                subprocess.run(
                    ["am", "start", "-a", "android.intent.action.VIEW", "-d", f"market://details?id={pkg}"],
                    check=False,
                )
                input("   Pulsa ENTER cuando pulses Instalar para continuar con la siguiente...")

    write_log("INFO", "Despliegue finalizado.")
    print(f"\nDespliegue finalizado. Registro guardado en: {LOG_FILE}")

def do_list(backup_path: str):
    if not os.path.exists(backup_path):
        print("No hay respaldo previo. Generando escaneo primero...")
        do_backup(backup_path, DEFAULT_OBTAINIUM, export_local_apks=False)
        if not os.path.exists(backup_path):
            return

    with open(backup_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    md_lines = ["# Inventario de aplicaciones instaladas\n"]
    foss = data.get("foss_auto", [])
    play = data.get("play_store", [])
    other = data.get("other_apps", [])
    bat = set(data.get("battery_unrestricted", []))

    print(f"\n=== APPS FOSS ({len(foss)}) ===")
    md_lines.append(f"## Apps FOSS ({len(foss)})")
    for a in foss:
        mark = " [Batería sin restricciones]" if a["package"] in bat else ""
        print(f"  • {a['name']} ({a['package']}) [{a['source']}]{mark}")
        md_lines.append(f"- **{a['name']}** (`{a['package']}`) — {a['source']}{mark}")

    print(f"\n=== GOOGLE PLAY ({len(play)}) ===")
    md_lines.append(f"\n## Google Play ({len(play)})")
    for pkg in play:
        mark = " [Batería sin restricciones]" if pkg in bat else ""
        print(f"  • {pkg}{mark}")
        md_lines.append(f"- `{pkg}`{mark}")

    print(f"\n=== OTRAS / LOCALES ({len(other)}) ===")
    md_lines.append(f"\n## Otras / Locales ({len(other)})")
    for item in other:
        pkg = item["package"]
        mark = " [Batería sin restricciones]" if pkg in bat else ""
        print(f"  • {pkg} (instalador: {item.get('installer', 'null')}){mark}")
        md_lines.append(f"- `{pkg}` (instalador: `{item.get('installer', 'null')}`){mark}")

    md_path = f"{DATA_DIR}/lista_apps.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")
    print(f"\nLista legible exportada en: {md_path}")

def main():
    args = sys.argv[1:]
    if not args or args[0] not in ("--backup", "--restore", "--list"):
        print("DroidSeed - Respaldo y despliegue unificado de apps en Android (Termux + Shizuku)")
        print("\nUso:")
        print("  python3 droid_seed.py --backup [--export-apks]   Genera respaldo (y extrae APKs locales sin repo)")
        print("  python3 droid_seed.py --list                     Muestra y exporta la lista legible en lista_apps.md")
        print("  python3 droid_seed.py --restore [--dry-run]      Instala vía Shizuku (o simula sin cambios)")
        sys.exit(0)

    if args[0] == "--backup":
        do_backup(DEFAULT_BACKUP, DEFAULT_OBTAINIUM, export_local_apks=("--export-apks" in args))
    elif args[0] == "--list":
        do_list(DEFAULT_BACKUP)
    else:
        do_restore(DEFAULT_BACKUP, dry_run=("--dry-run" in args))

if __name__ == "__main__":
    main()
