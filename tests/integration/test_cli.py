"""Integration tests for the immich-addons Typer CLI."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from immich_addons import __version__
from immich_addons.cli import app
from immich_addons.xmp import XmpMetadata, write_xmp_atomic

runner = CliRunner()


def test_cli_version_and_xmp_inspect(tmp_path: Path) -> None:
    ver_res = runner.invoke(app, ["version"])
    assert ver_res.exit_code == 0
    assert __version__ in ver_res.stdout

    xmp_path = tmp_path / "sample.xmp"
    write_xmp_atomic(xmp_path, XmpMetadata(rating=4, tags=["nature/trees"], label="Pick"))

    inspect_res = runner.invoke(app, ["xmp", "inspect", str(xmp_path)])
    assert inspect_res.exit_code == 0
    assert "Rating: 4" in inspect_res.stdout
    assert "nature/trees" in inspect_res.stdout
    assert "Label: Pick" in inspect_res.stdout
