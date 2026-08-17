# Base image: Microsoft's Python dev container image (includes non-root
# "vscode" user, common CLI tools, and Python already installed).
FROM mcr.microsoft.com/devcontainers/python:1-3.12-bookworm

# Install uv by copying the official static binary from Astral's image.
# This is the approach recommended by Astral's own documentation and
# avoids depending on network scripts or pip at build time.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# openssh-client is required for `git push`/`git pull` over SSH (e.g.
# git@gitlab.com) and for SSH agent forwarding to work inside the
# container. The base image usually already has it, but this makes it
# explicit/guaranteed rather than assumed.
#
# NOTE: the base image also ships an apt source for Yarn
# (dl.yarnpkg.com) that we don't use for this Python project. Its
# signing key is frequently unreachable/expired, which makes a plain
# `apt-get update` fail with "NO_PUBKEY" even though it has nothing to
# do with the package we're installing. Remove that source first so
# the build isn't dependent on an unused, unreliable third-party repo.
RUN rm -f /etc/apt/sources.list.d/yarn.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends openssh-client \
    && rm -rf /var/lib/apt/lists/*

# Make sure the uv-managed virtual environment's binaries are on PATH
# for every shell/process in the container (interactive or not).
ENV PATH="/workspaces/rag-chatbot-agnet/.venv/bin:$PATH" \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/workspaces/rag-chatbot-agnet/.venv \
    UV_PYTHON_PREFERENCE=only-managed

# Do everything else as the non-root "vscode" user (already created by
# the base image) so file ownership matches the user the container runs
# as, and so uv's downloaded Python interpreters land in that user's
# home directory where it has write access.
USER vscode

# Let uv manage/download its own Python interpreter so behavior is
# identical no matter what the host system looks like.
RUN uv python install 3.12
