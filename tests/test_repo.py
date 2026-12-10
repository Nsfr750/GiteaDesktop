"""Test del wrapper Git ``Repo`` su un repository temporaneo reale."""

import os
import subprocess

import pytest

import main


@pytest.fixture
def repo(tmp_path):
    """Repository git temporaneo con un commit iniziale."""
    d = str(tmp_path)
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")

    def g(*a):
        return subprocess.run(["git"] + list(a), cwd=d, check=True,
                              capture_output=True, env=env)

    g("init", "-b", "main")
    g("config", "user.email", "test@example.com")
    g("config", "user.name", "Test")
    with open(os.path.join(d, "f.txt"), "w", encoding="utf-8") as f:
        f.write("hello\n")
    g("add", "f.txt")
    g("commit", "-m", "init")
    return main.Repo(d)


def test_branch(repo):
    assert repo.branch() == "main"


def test_has_head(repo):
    assert repo.has_head()


def test_log(repo):
    commits = repo.log()
    assert len(commits) == 1
    assert commits[0]["subject"] == "init"
    assert commits[0]["author"] == "Test"
    assert commits[0]["parents"] == []


def test_status_clean(repo):
    assert repo.status() == []


def test_status_modified_and_untracked(repo):
    with open(os.path.join(repo.path, "f.txt"), "a", encoding="utf-8") as f:
        f.write("changed\n")
    open(os.path.join(repo.path, "new.txt"), "w").close()
    entries = repo.status()
    paths = {e["path"]: e["x"] + e["y"] for e in entries}
    assert paths["f.txt"].strip() in {"M", "MM", "AM"}
    assert paths["new.txt"] == "??"


def test_state_none(repo):
    assert repo.state() is None


def test_g_raw_binary(repo):
    rc, out = repo.g_raw("show", "HEAD:f.txt")
    assert rc == 0
    assert out == b"hello\n"


def test_graph_lanes_linear():
    commits = [
        {"hash": "C", "parents": ["B"]},
        {"hash": "B", "parents": ["A"]},
        {"hash": "A", "parents": []},
    ]
    width = main.MainWindow._graph_lanes(commits)
    assert width == 1
    for c in commits:
        lane, expected, up, down, edges = c["graph"]
        assert lane == 0
        assert edges == []


def test_graph_lanes_merge():
    commits = [
        {"hash": "M", "parents": ["A", "B"]},
        {"hash": "A", "parents": ["R"]},
        {"hash": "B", "parents": ["R"]},
        {"hash": "R", "parents": []},
    ]
    width = main.MainWindow._graph_lanes(commits)
    assert width == 2
    m = commits[0]["graph"]
    assert m[0] == 0           # lane del merge
    assert (0, 1) in m[4]      # diagonale verso il secondo genitore
