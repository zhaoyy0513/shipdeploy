import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "worker"))
os.environ["SHIPDEPLOY_ALLOW_LOCAL"] = "1"

import deploy_engine
from deploy_engine import (
    DeployEngine,
    DeploymentStore,
    detect_stack,
    generate_dockerfile,
    parse_github_url,
)

EXAMPLES = Path(__file__).parent.parent / "examples" / "hello-static"


@pytest.fixture()
def engine(tmp_path):
    store = DeploymentStore(tmp_path / "data")
    return DeployEngine(store=store, data_dir=tmp_path / "data")


def test_parse_github_url_accepts_https_and_ssh():
    assert parse_github_url("https://github.com/mdn/beginner-html-site-styled") == (
        "mdn",
        "beginner-html-site-styled",
        "https://github.com/mdn/beginner-html-site-styled.git",
    )
    assert parse_github_url("git@github.com:octocat/Hello-World.git")[0] == "octocat"
    assert parse_github_url("github.com/a/b/tree/main")[1] == "b"


def test_parse_github_url_rejects_other_hosts():
    for bad in ("https://gitlab.com/a/b", "https://example.com/a/b", "not a url", ""):
        with pytest.raises(ValueError):
            parse_github_url(bad)


def test_detect_static_stack():
    stack = detect_stack(EXAMPLES)
    assert stack.kind == "static"


def test_detect_node_static_stack(tmp_path):
    (tmp_path / "package.json").write_text('{"name":"x","scripts":{"build":"vite build"},"devDependencies":{"vite":"^5"}}')
    stack = detect_stack(tmp_path)
    assert stack.kind == "node-static"
    assert "vite" in stack.details["framework_hints"]


def test_detect_python_stack(tmp_path):
    (tmp_path / "requirements.txt").write_text("fastapi\nuvicorn\n")
    (tmp_path / "main.py").write_text("from fastapi import FastAPI\napp = FastAPI()\n")
    stack = detect_stack(tmp_path)
    assert stack.kind == "python-server"
    assert stack.details["framework"] == "fastapi"
    dockerfile = generate_dockerfile(stack)
    assert "uvicorn" in dockerfile and "main:app" in dockerfile


def test_detect_unknown_stack(tmp_path):
    (tmp_path / "README.md").write_text("# hello\n")
    assert detect_stack(tmp_path).kind == "unknown"


def test_deploy_static_example_goes_live(engine):
    dep = engine.create_deployment(str(EXAMPLES))
    dep = engine.deploy(dep)
    assert dep.status == "live", dep.error
    assert dep.health["ok"] is True
    index = engine.static_file(dep, "")
    assert index is not None
    assert "Deployed by ShipDeploy" in index.read_text()
    css = engine.static_file(dep, "style.css")
    assert css is not None and css.is_file()


def test_static_file_blocks_path_traversal(engine):
    dep = engine.create_deployment(str(EXAMPLES))
    dep = engine.deploy(dep)
    assert engine.static_file(dep, "../../deployments.json") is None
    assert engine.static_file(dep, "..%2f..%2fsecret") is None


def test_deploy_unknown_repo_fails_honestly(engine, tmp_path):
    empty = tmp_path / "empty-repo"
    empty.mkdir()
    (empty / "README.md").write_text("# nothing deployable\n")
    dep = engine.create_deployment(str(empty))
    dep = engine.deploy(dep)
    assert dep.status == "failed"
    assert "could not detect" in dep.error


def test_python_repo_without_docker_is_plan_ready(engine, tmp_path, monkeypatch):
    monkeypatch.setattr(deploy_engine, "_docker_available", lambda: False)
    repo = tmp_path / "py-repo"
    repo.mkdir()
    (repo / "requirements.txt").write_text("fastapi\nuvicorn\n")
    (repo / "main.py").write_text("from fastapi import FastAPI\napp = FastAPI()\n")
    dep = engine.create_deployment(str(repo))
    dep = engine.deploy(dep)
    assert dep.status == "plan_ready"
    assert "uvicorn" in dep.dockerfile
    assert dep.plan
