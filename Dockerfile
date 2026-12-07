# Try BrokenSince without cloning, without an API key:
#   docker run --rm --network none ghcr.io/aimanmalib/brokensince
# re-runs the committed test for demo case 1 (#71567) on pandas 3.0.6, 3.1.0 and 3.1.1 and prints PROVEN or NOT PROVEN.
# The image is the sandbox (D44): the test runs in a child interpreter as user 65534, with only pandas + pytest on its path.
# Those three pandas releases are installed at build time, so the default command needs no network. Another proven issue:
#   docker run --rm ghcr.io/aimanmalib/brokensince verify <issue>     (installs its pandas releases from PyPI first)
# No secret is copied in (.dockerignore keeps state/ and .env out). SIE and Claude are not called by `verify`.
FROM python:3.12-slim@sha256:191083cdf6c7bda8c76158983163ead5d5cf7b77cf3033e805bb0f5296f51b4b
COPY --from=ghcr.io/astral-sh/uv:0.12.5 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never UV_PROJECT_ENVIRONMENT=/app/.venv \
    BROKENSINCE_CACHE=/cache BROKENSINCE_SANDBOX=local PATH=/app/.venv/bin:$PATH
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY brokensince ./brokensince
COPY config ./config
COPY locales ./locales
COPY eval ./eval
RUN uv sync --frozen --no-dev --python /usr/local/bin/python3 \
 && python -c "from brokensince import sandbox, verify; [sandbox.build_env(v) for v, _, _ in verify.expectations(__import__('json').loads(verify.find(71567).read_text()))]" \
 && rm -rf /root/.cache \
 && chown -R 65534:65534 /cache
USER 65534:65534
ENV HOME=/tmp UV_CACHE_DIR=/tmp/uv
LABEL org.opencontainers.image.source=https://github.com/aimanmalib/brokensince \
      org.opencontainers.image.description="BrokenSince: re-run a committed pandas bug proof offline, no API key" \
      org.opencontainers.image.licenses=Apache-2.0
ENTRYPOINT ["brokensince"]
CMD ["verify", "71567"]
