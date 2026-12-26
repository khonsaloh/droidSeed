#!/usr/bin/env python3
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

DOT = chr(46)
DEFAULT_BACKUP = "/sdcard/Download/full_phone_deploy.json"
DEFAULT_OBTAINIUM = "/sdcard/Download/obtainium_import.json"
CUSTOM_REPOS_FILE = "/sdcard/Download/custom_repos.json"
LOCAL_SPLITS_DIR = "/sdcard/Download/DroidSeed_Splits"
TMP_DIR = "/data/local/tmp/droid_seed"

def http_get_bytes(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "DroidSeed/1.2"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()

def fetch_fdroid_index(base_url: str) -> dict:
    url = f"{base_url}/index-v1.jar"
    print(f"   Consultando índice {base_url} ...")
    data = http_get_bytes(url, timeout=35)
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
                "sha256": v0.get("hash", "") if v0.get("hashType") == "sha256" else "",
            }
    return result

def fetch_obtainium_crowdsourced() -> dict:
    url = f"https://raw{DOT}githubusercontent{DOT}com/ImranR98/apps{DOT}obtainium{DOT}imranr{DOT}dev/main/data/apps.json"
    print("   Consultando catálogo comunitario de Obtainium ...")
    try:
        items = json.loads(http_get_bytes(url, timeout=25).decode("utf-8"))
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
    api_url = f"https://api{DOT}github{DOT}com/repos/{repo}/releases/latest"
    try:
        data = json.loads(http_get_bytes(api_url, timeout=15).decode("utf-8"))
        valid_ext = (".apk", ".apkm", ".xapk", ".apks")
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

def get_installer(pkg: str) -> str:
    out = subprocess.run(["pm", "list", "packages", "-i", pkg], capture_output=True, text=True).stdout
    if "installer=" in out:
        return out.split("installer=")[-1].strip()
    return "null"

def get_battery_whitelist(user_pkgs: set) -> list:
    out = subprocess.run(["dumpsys", "deviceidle", "whitelist"], capture_output=True, text=True).stdout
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

        # Instalación simple si es un único APK
        if len(apk_files) == 1:
            remote_apk = f"{TMP_DIR}/{pkg_id}.apk"
            cmd = f"cp '{apk_files[0]}' '{remote_apk}' && pm install -r -g '{remote_apk}' && rm -f '{remote_apk}'"
            res = subprocess.run(["rish", "-c", cmd], capture_output=True, text=True)
            ok = "Success" in res.stdout
            return ok, res.stderr.strip() or res.stdout.strip()

        # Instalación de Split APKs mediante sesión pm install-create / write / commit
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

def do_backup(backup_path: str, obtainium_path: str):
    print("1. Escaneando aplicaciones instaladas y optimizaciones de batería...")
    out = subprocess.check_output(["pm", "list", "packages", "-3"]).decode()
    installed = sorted([l.replace("package:", "").strip() for l in out.splitlines() if l.startswith("package:")])
    installed_set = set(installed)
    battery_unrestricted = get_battery_whitelist(installed_set)
    print(f"   {len(installed)} apps detectadas ({len(battery_unrestricted)} sin restricciones de batería).")

    izzy = fetch_fdroid_index(f"https://apt{DOT}izzysoft{DOT}de/fdroid/repo")
    fdroid = fetch_fdroid_index(f"https://f-droid{DOT}org/repo")
    crowd_repos = fetch_obtainium_crowdsourced()
    crowd_repos.update(load_custom_repos())

    foss_auto, play_store, other_apps, obtainium_list = [], [], [], []
    github_candidates = []

    for pkg in installed:
        installer = get_installer(pkg)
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
            other_apps.append({"package": pkg, "installer": installer})

    if github_candidates:
        print(f"   Resolviendo {len(github_candidates)} repositorios de GitHub en paralelo...")
        with ThreadPoolExecutor(max_workers=4) as pool:
            future_map = {
                pool.submit(resolve_github_latest_asset, info["url"]): (pkg, inst, info)
                for pkg, inst, info in github_candidates
            }
            for fut in as_completed(future_map):
                pkg, inst, info = future_map[fut]
                apk_url = fut.result()
                if apk_url:
                    foss_auto.append({"package": pkg, "source": info["url"], "name": info["name"], "apk_url": apk_url, "sha256": ""})
                else:
                    other_apps.append({"package": pkg, "installer": inst, "repo": info["url"]})
                obtainium_list.append({"id": pkg, "url": info["url"], "author": "Obtainium", "name": info["name"]})

    foss_auto.sort(key=lambda x: x["package"])
    payload = {
        "foss_auto": foss_auto,
        "play_store": play_store,
        "other_apps": other_apps,
        "battery_unrestricted": battery_unrestricted,
    }
    with open(backup_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    with open(obtainium_path, "w", encoding="utf-8") as f:
        json.dump({"apps": obtainium_list}, f, indent=2, ensure_ascii=False)

    print("
=== RESUMEN DEL RESPALDO ===")
    print(f"• {len(foss_auto)} apps FOSS listas (APK / Split APK + SHA-256) -> {backup_path}")
    print(f"• {len(obtainium_list)} fuentes exportadas para Obtainium -> {obtainium_path}")
    print(f"• {len(play_store)} apps de Google Play / Bancarias.")
    print(f"• {len(battery_unrestricted)} apps guardadas en lista blanca de batería.")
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

def do_restore(backup_path: str):
    if not os.path.exists(backup_path):
        print(f"Error: No se encuentra {backup_path}. Ejecuta primero --backup.")
        sys.exit(1)

    with open(backup_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    foss = data.get("foss_auto", [])
    print(f"=== FASE 1: Descargando e instalando {len(foss)} apps FOSS vía Shizuku ===")
    subprocess.run(["rish", "-c", f"mkdir -p {TMP_DIR}"], check=False)

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(download_and_verify, app): app for app in foss}
        for idx, fut in enumerate(as_completed(futures), 1):
            app = futures[fut]
            pkg, name = app["package"], app["name"]
            local_file = None
            try:
                local_file = fut.result()
                ok, msg = install_apk_or_bundle(local_file, pkg)
                if ok:
                    print(f"[{idx}/{len(foss)}] OK: {name}")
                else:
                    print(f"[{idx}/{len(foss)}] Aviso en {name}: {msg}")
            except Exception as e:
                print(f"[{idx}/{len(foss)}] Error en {name}: {e}")
            finally:
                if local_file and os.path.exists(local_file):
                    os.remove(local_file)

    # Instalar paquetes Split locales opcionales colocados en /sdcard/Download/DroidSeed_Splits
    if os.path.isdir(LOCAL_SPLITS_DIR):
        bundles = [
            os.path.join(LOCAL_SPLITS_DIR, fn)
            for fn in sorted(os.listdir(LOCAL_SPLITS_DIR))
            if fn.lower().endswith((".apk", ".apkm", ".xapk", ".apks"))
        ]
        if bundles:
            print(f"
=== FASE 1B: Instalando {len(bundles)} paquetes Split locales ===")
            for idx, bpath in enumerate(bundles, 1):
                bname = os.path.basename(bpath)
                ok, msg = install_apk_or_bundle(bpath, f"local_{idx}")
                print(f"[{idx}/{len(bundles)}] {bname}: {'OK' if ok else msg}")

    subprocess.run(["rish", "-c", f"rm -rf {TMP_DIR}"], check=False)

    whitelist = data.get("battery_unrestricted", [])
    if whitelist:
        print(f"
=== FASE 2: Restaurando 'Sin restricciones' de batería en {len(whitelist)} apps ===")
        for pkg in whitelist:
            subprocess.run(["rish", "-c", f"cmd deviceidle whitelist +{pkg}"], capture_output=True)
        print("   Optimización de batería restaurada.")

    play = data.get("play_store", [])
    if play:
        print(f"
=== FASE 3: {len(play)} apps de Google Play / Bancarias ===")
        ans = input("¿Abrir cada ficha en Google Play en cola para pulsar Instalar? (s/n): ").strip().lower()
        if ans == "s":
            for idx, pkg in enumerate(play, 1):
                print(f"[{idx}/{len(play)}] Abriendo Play Store para {pkg}...")
                subprocess.run(
                    ["am", "start", "-a", "android.intent.action.VIEW", "-d", f"market://details?id={pkg}"],
                    check=False,
                )
                input("   Pulsa ENTER cuando pulses Instalar para continuar con la siguiente...")

    print("
Despliegue finalizado.")

def do_list(backup_path: str):
    if not os.path.exists(backup_path):
        print("No hay respaldo previo. Generando escaneo primero...")
        do_backup(backup_path, DEFAULT_OBTAINIUM)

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

    print(f"\n=== GOOGLE PLAY / BANCARIAS ({len(play)}) ===")
    md_lines.append(f"\n## Google Play / Bancarias ({len(play)})")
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

    md_path = "/sdcard/Download/lista_apps.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")
    print(f"\nLista legible exportada en: {md_path}")

def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("--backup", "--restore", "--list"):
        print("DroidSeed - Respaldo y despliegue unificado de apps en Android (Termux + Shizuku)")
        print("\nUso:")
        print("  python3 droid_seed.py --backup    Genera full_phone_deploy.json y obtainium_import.json")
        print("  python3 droid_seed.py --restore   Instala APKs y Split APKs (.apkm/.xapk) vía Shizuku")
        print("  python3 droid_seed.py --list      Muestra y exporta la lista legible en lista_apps.md")
        sys.exit(0)

    if sys.argv[1] == "--backup":
        do_backup(DEFAULT_BACKUP, DEFAULT_OBTAINIUM)
    elif sys.argv[1] == "--list":
        do_list(DEFAULT_BACKUP)
    else:
        do_restore(DEFAULT_BACKUP)

if __name__ == "__main__":
    main()
