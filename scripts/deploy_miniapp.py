"""Costruisce la Mini App e la pubblica sul branch gh-pages (GitHub Pages).

Uso:  python scripts/deploy_miniapp.py [--force]

Prima di pubblicare confronta gli id con quelli gia' pubblicati: se un id ora indica un punto con
nome o posizione diversi (la fonte ha rinumerato), i "trovato" salvati finirebbero sui punti
sbagliati, quindi si ferma. --force pubblica lo stesso.
Il branch gh-pages viene riscritto ogni volta (force-push): main non cambia.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from leonida.miniapp_export import check_ids  # noqa: E402


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True,
                          encoding="utf-8").stdout


def published_manifest(repo: Path) -> dict | None:
    """manifest.json dell'ultima pubblicazione (branch gh-pages su origin), None se non c'e'."""
    try:
        _git(repo, "fetch", "-q", "origin", "gh-pages")
    except subprocess.CalledProcessError:
        return None
    return json.loads(_git(repo, "show", "FETCH_HEAD:manifest.json"))


def _rm_readonly(func, path, _exc):
    os.chmod(path, stat.S_IWRITE)  # Windows: gli oggetti git sono in sola lettura
    func(path)


def publish(site: Path, remote_url: str, message: str) -> None:
    site = Path(site)
    try:
        _git(site, "init", "-q")
        _git(site, "checkout", "-q", "-b", "gh-pages")
        _git(site, "add", "-A")
        _git(site, "commit", "-q", "-m", message)
        _git(site, "push", "-q", "--force", remote_url, "HEAD:gh-pages")
    finally:
        if (site / ".git").exists():
            shutil.rmtree(site / ".git", onerror=_rm_readonly)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="pubblica anche se degli id sono cambiati")
    args = ap.parse_args()
    out = ROOT / "build" / "miniapp"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_miniapp.py"), "--out", str(out)])
    if r.returncode:
        return r.returncode
    old = published_manifest(ROOT)
    if old is not None:
        new = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        problems = check_ids(old, new)
        if problems:
            print(f"{len(problems)} id indicano ora punti diversi (i 'trovato' finirebbero sul punto sbagliato):")
            print("\n".join("- " + p for p in problems[:30]))
            if not args.force:
                print("Pubblicazione annullata. Usa --force solo se sai cosa stai facendo.")
                return 1
    remote = _git(ROOT, "remote", "get-url", "origin").strip()
    publish(out, remote, f"Mini App {date.today().isoformat()}")
    print("Pubblicato su gh-pages. Se e' la prima volta: GitHub > Settings > Pages > Branch gh-pages / root.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
