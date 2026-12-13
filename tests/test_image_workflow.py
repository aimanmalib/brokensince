"""The published image is signed and checked before it runs (.github/workflows/image.yml).

Plain-text checks (no YAML dependency): every action is pinned to a 40-character commit, the push job may sign
(`id-token` + `attestations` write), the attestation names the pushed digest, and the registry job runs
`gh attestation verify` before `docker run`.
"""
import re
from pathlib import Path

WF = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "image.yml").read_text()
IMAGE = "ghcr.io/aimanmalib/brokensince"


def job(name: str) -> str:
    """Text of one job under `jobs:` (two-space indented key up to the next one)."""
    body = WF.split("\njobs:\n", 1)[1]
    m = re.search(rf"^  {re.escape(name)}:\n(.*?)(?=^  \S|\Z)", body, re.S | re.M)
    assert m, f"job {name} missing"
    return m.group(1)


def permissions(text: str) -> dict:
    m = re.search(r"^    permissions:\n((?:^      \S.*\n)+)", text, re.M)
    assert m, "job has no permissions block"
    return dict(line.strip().split(": ", 1) for line in m.group(1).splitlines())


def test_every_action_is_pinned_to_a_full_commit_sha():
    uses = re.findall(r"uses:\s*(\S+)", WF)
    assert uses
    for ref in uses:
        assert re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", ref), ref


def test_push_job_can_sign_and_attests_the_pushed_digest():
    push = job("push")
    assert permissions(push) == {
        "contents": "read", "packages": "write", "id-token": "write", "attestations": "write"}
    assert re.search(r"- id: build\n\s+uses: docker/build-push-action@", push)
    attest = push.split("actions/attest-build-provenance@", 1)
    assert len(attest) == 2, "no attest-build-provenance step"
    assert re.match(r"[0-9a-f]{40} ", attest[1])
    assert f"subject-name: {IMAGE}\n" in attest[1]
    assert "subject-digest: ${{ steps.build.outputs.digest }}" in attest[1]
    assert "push-to-registry: true" in attest[1]
    assert push.index("docker/build-push-action@") < push.index("actions/attest-build-provenance@")


def test_both_tags_are_still_pushed():
    push = job("push")
    assert f"{IMAGE}:latest" in push
    assert f"{IMAGE}:${{{{ github.sha }}}}" in push


def test_registry_job_verifies_the_attestation_before_running_the_image():
    run = job("run-from-registry")
    assert "needs: push" in run
    assert permissions(run).get("contents") == "read"
    assert "write" not in permissions(run).values()
    verify = f"gh attestation verify oci://{IMAGE}:${{{{ github.sha }}}} -R ${{{{ github.repository }}}}"
    assert verify in run
    assert "GH_TOKEN: ${{ github.token }}" in run
    assert run.index(verify) < run.index("docker run --rm --network none")
