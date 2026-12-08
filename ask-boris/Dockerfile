# The image of ask-boris's service (design task T-14, its later part;
# docs/design.md, "Deployment and operations": "Image"; tests in
# tests/test_dockerfile.py).
#
# THE BUILD CONTEXT IS THE REPOSITORY'S ROOT, not this folder, because the
# service installs platform's library from platform/lib/python at the same
# commit (contract C-009, rule C009-1; OPEN_QUESTIONS.md, OQ-039; S-67):
#
#   docker build -f ask-boris/Dockerfile -t ask-boris .      (from the root)
#
# On Railway the service's root folder is the repository's root and its
# Dockerfile path is ask-boris/Dockerfile (asked of platform, OQ-039).
#
# The build reads the pinned sources from GitHub, without a key, as the
# tests and the eval run do. It checks the recorded index version against
# its own computation and fails when they differ (R-018), then writes the
# passages the image holds (R-017: as production reads them, so no
# synthetic source). No key is read or written, and no embedding: the
# index's embeddings live in the database.

FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS build
ENV PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
# The source reader checks that each pin is on its repository's default
# branch by fetching that branch's history with git (docs/design.md, "The
# version is recorded in the commit"). Git is in this stage only.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /repo

# Packages from the index, every one from a lock with hashes, in the order
# scripts/test.sh installs them (C-005, rule C005-10).
COPY evals/harness/requirements.lock evals/harness/requirements.lock
COPY ask-boris/requirements.lock ask-boris/requirements.lock
RUN python -m venv /venv \
    && /venv/bin/pip install --quiet --require-hashes --only-binary :all: -r evals/harness/requirements.lock \
    && /venv/bin/pip install --quiet --require-hashes --only-binary :all: -r ask-boris/requirements.lock

# Platform's library from this commit, never looked up on the index (OQ-050).
COPY platform/lib/python platform/lib/python
RUN /venv/bin/pip install --quiet --no-index --no-deps --no-build-isolation platform/lib/python

# The version check reads platform's rate for the embedding model and the
# eval set's expected sources; neither goes into the final image.
COPY platform/config platform/config
COPY ask-boris ask-boris
WORKDIR /repo/ask-boris
RUN /venv/bin/python -m ask_boris.version_file check \
    && /venv/bin/python -m ask_boris.image \
    && /venv/bin/pip install --quiet --no-index --no-deps --no-build-isolation .


FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS service
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH=/venv/bin:$PATH
COPY --from=build /venv /venv
WORKDIR /app
# What the start program reads from the image (ask_boris/serve.py): the
# passages and the recorded version. Since S-66 the eval set stays out.
COPY --from=build /repo/ask-boris/build/passages.json build/passages.json
COPY --from=build /repo/ask-boris/sources/index-version sources/index-version
# An unprivileged user; nothing in /app is writable by it.
RUN useradd --system --no-create-home --uid 10001 service
USER 10001:10001
# The port is only a default: the start program listens on PORT.
EXPOSE 8080
CMD ["python", "-m", "ask_boris.serve"]
