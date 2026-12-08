import importlib.util
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("deploy_miniapp", ROOT / "scripts" / "deploy_miniapp.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def _repos(tmp_path):
    remote = tmp_path / "remote.git"
    _git(tmp_path, "init", "--bare", "-q", str(remote))
    work = tmp_path / "work"
    _git(tmp_path, "clone", "-q", str(remote), str(work))
    return remote, work


def _site(tmp_path, manifest):
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text("<p>ok</p>")
    (site / "manifest.json").write_text(json.dumps(manifest))
    return site


def test_publish_creates_branch(tmp_path):
    mod = _load()
    remote, _ = _repos(tmp_path)
    site = _site(tmp_path, {"a": ["A", 1.0, 2.0]})
    mod.publish(site, str(remote), "prova")
    assert "index.html" in _git(remote, "ls-tree", "--name-only", "gh-pages")
    assert not (site / ".git").exists()


def test_published_manifest_none_without_branch(tmp_path):
    _, work = _repos(tmp_path)
    assert _load().published_manifest(work) is None


def test_published_manifest_reads_file(tmp_path):
    mod = _load()
    remote, work = _repos(tmp_path)
    mod.publish(_site(tmp_path, {"a": ["A", 1.0, 2.0]}), str(remote), "prova")
    assert mod.published_manifest(work) == {"a": ["A", 1.0, 2.0]}
