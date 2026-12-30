"""Tests for the catalog metadata rendering and the scan gate."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT_ROOT / "scripts"


def _run(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
        cwd=PROJECT_ROOT,
        timeout=120,
    )


def test_render_catalog_metadata_requires_a_real_sha(tmp_path: Path):
    result = _run(
        "render_catalog_metadata.py",
        "--image",
        "does-not-matter:latest",
        "--source-sha",
        "not-a-sha",
        "--version",
        "3.0.1",
        "--output-dir",
        str(tmp_path),
    )
    assert result.returncode != 0
    assert "40-character" in result.stderr


def test_render_catalog_metadata_rejects_unpublished_images(tmp_path: Path):
    result = _run(
        "render_catalog_metadata.py",
        "--image",
        "percival-deep-research:never-pushed",
        "--source-sha",
        "a" * 40,
        "--version",
        "3.0.1",
        "--output-dir",
        str(tmp_path),
    )
    assert result.returncode != 0
    assert "RepoDigest" in result.stderr or "no RepoDigest" in result.stderr


def test_scan_gate_reports_unrecorded_findings(tmp_path: Path):
    report = {
        "Results": [
            {
                "Vulnerabilities": [
                    {"VulnerabilityID": "CVE-1111-2222"},
                    {"VulnerabilityID": "CVE-3333-4444"},
                ]
            }
        ]
    }
    report_path = tmp_path / "trivy.json"
    report_path.write_text(json.dumps(report))

    vex_path = tmp_path / "vex.json"
    vex_path.write_text(
        json.dumps(
            {
                "statements": [
                    {"vulnerability": {"name": "CVE-1111-2222"}},
                ]
            }
        )
    )

    result = _run(
        "check_trivy_findings.py",
        "--report",
        str(report_path),
        "--known",
        str(vex_path),
    )
    assert result.returncode == 1
    assert "CVE-3333-4444" in result.stderr
    assert "CVE-1111-2222" not in result.stderr


def test_scan_gate_accepts_recorded_findings(tmp_path: Path):
    report = {"Results": [{"Vulnerabilities": [{"VulnerabilityID": "CVE-1111-2222"}]}]}
    report_path = tmp_path / "trivy.json"
    report_path.write_text(json.dumps(report))

    vex_path = tmp_path / "vex.json"
    vex_path.write_text(json.dumps({"statements": [{"vulnerability": {"name": "CVE-1111-2222"}}]}))

    result = _run(
        "check_trivy_findings.py",
        "--report",
        str(report_path),
        "--known",
        str(vex_path),
    )
    assert result.returncode == 0


@pytest.mark.skipif(
    not (PROJECT_ROOT / "docs" / "security" / "vex-2026-10-28.json").exists(),
    reason="no VEX document recorded",
)
def test_recorded_vex_covers_every_statement_with_a_decision():
    vex = json.loads((PROJECT_ROOT / "docs" / "security" / "vex-2026-10-28.json").read_text())
    statements = vex["statements"]
    assert statements, "the VEX document must record the open findings"
    for statement in statements:
        assert statement["vulnerability"]["name"]
        assert statement["status"] == "under_investigation", (
            "an open finding must not be declared resolved without an upgrade"
        )
        assert statement["justification"].strip(), (
            "every statement needs the owner decision that justifies it"
        )
        assert statement["products"], "every statement must name the affected product"


def test_release_caller_matches_the_shared_workflow_contract():
    ci = (PROJECT_ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    release = (PROJECT_ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    smoke = (PROJECT_ROOT / "scripts/docker-release-smoke.sh").read_text(encoding="utf-8")
    probe = (PROJECT_ROOT / "scripts/docker_direct_pipeline_probe.py").read_text(encoding="utf-8")

    assert "workflow_call:" in ci
    assert 'python-version: "3.12"' in ci or "python-version: '3.12'" in ci
    assert "tomllib" in ci
    assert "aquasecurity/trivy-action@0.30.0" not in ci
    assert re.search(r"aquasecurity/trivy-action@[0-9a-f]{40}", ci)

    assert "uses: ./.github/workflows/ci.yml" in release
    # The pinned shared workflow must carry the destination guard: it proves,
    # with an unambiguous MANIFEST_UNKNOWN from the registry, that the
    # version tag is absent before the image is published. Re-pinning to a
    # SHA without that guard has to be an explicit, reviewed decision.
    assert (
        "p-bean-labs/percival-agentmail-mcp/.github/workflows/"
        "publish-mcp-dockerhub.yml@bad121104a47af557a10d0b8cc454b5270f82f00"
    ) in release
    assert release.count("publish-mcp-dockerhub.yml@") == 1
    assert "image: percival-deep-research" in release
    assert "DOCKERHUB_USERNAME: ${{ secrets.DOCKERHUB_USERNAME }}" in release
    assert "DOCKERHUB_TOKEN: ${{ secrets.DOCKERHUB_TOKEN }}" in release
    assert "contents: read" in release
    assert "id-token: write" in release
    assert "attestations: write" in release

    assert "--expected-version" in smoke
    assert "ExposedPorts" not in smoke
    assert "HostConfig.PortBindings" in probe


def test_reproducible_build_script_loads_a_single_image():
    script = (PROJECT_ROOT / "scripts/check_reproducible_build.sh").read_text(encoding="utf-8")
    ci = (PROJECT_ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")

    assert "docker buildx build" in script
    assert "--load" in script
    assert "--provenance=false" in script
    assert "--sbom=false" in script
    assert "docker image rm" in script
    assert "check_reproducible_build.sh" in ci
    assert "docker buildx prune -af" in ci


def test_publish_scan_writes_the_report_on_the_host():
    ci = (PROJECT_ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")

    assert '-v "$PWD:/work"' in ci
    assert "--output /work/trivy.json" in ci
    assert "--output trivy.json percival-deep-research:ci" not in ci
