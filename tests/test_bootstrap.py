from pathlib import Path
import sys
import helpdesk_app
import verifier

ROOT = Path(__file__).resolve().parents[1]


def test_python_version_and_isolated_packages():
    assert sys.version_info >= (3, 11)
    assert helpdesk_app is not None
    assert verifier is not None


def test_gitignore_excludes_egg_info_and_readme_uses_spawn_server():
    gitignore = (ROOT / ".gitignore").read_text()
    readme = (ROOT / "README.md").read_text()
    assert "*.egg-info/" in gitignore
    assert "--spawn-server" in readme

