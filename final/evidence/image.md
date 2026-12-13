# Signed image — evidence

The public image `ghcr.io/aimanmalib/brokensince` is built by `.github/workflows/image.yml` on GitHub-hosted runners.
Since commit `c2a2588` the workflow signs SLSA build provenance for the exact digest it pushes, and the next job
checks that signature before it runs the image.

| Field | Value |
|---|---|
| Commit | `c2a2588940867eace5d7659d18e3039e6b6b5bc9` |
| Tags | `latest`, `c2a2588940867eace5d7659d18e3039e6b6b5bc9` |
| Digest | `sha256:44aa5971e8edc90a931a41ecf8acd983237a5ef274be44958dd45dd4054ec926` |
| Workflow run | https://github.com/aimanmalib/brokensince/actions/runs/49119715205 (`push` success, `run-from-registry` success) |
| Attestations for the digest (GitHub REST `GET /repos/aimanmalib/brokensince/attestations/<digest>`) | 1 |
| Predicate type | `https://slsa.dev/provenance/v1` |
| Builder | `https://github.com/aimanmalib/brokensince/.github/workflows/image.yml@refs/heads/main` |

In the same run, the job `run-from-registry` passed its step "Verify the signed build provenance"
(`gh attestation verify oci://ghcr.io/aimanmalib/brokensince:c2a2588940867eace5d7659d18e3039e6b6b5bc9 -R aimanmalib/brokensince`)
and then pulled the image with no login and ran it offline; the run ended with
`PROVEN: every release behaves as the committed result says.`

## Check it yourself

No clone and no key needed; GitHub CLI 2.49 or newer:

```sh
gh attestation verify oci://ghcr.io/aimanmalib/brokensince:latest -R aimanmalib/brokensince
docker run --rm --network none ghcr.io/aimanmalib/brokensince@sha256:44aa5971e8edc90a931a41ecf8acd983237a5ef274be44958dd45dd4054ec926
```

`latest` moves when a later commit on `main` rebuilds the image; the digest above stays fixed to commit `c2a2588`.
