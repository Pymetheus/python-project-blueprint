# This Dockerfile was generated for [[PACKAGE_NAME]]

FROM ghcr.io/astral-sh/uv:0.13.13-python3.15-trixie-slim@sha256:5adee0041109ab30b5afbcef1c48d0b6a833365289434e95a404668d4d0a60ff AS builder

ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV UV_NO_DEV=1
ENV UV_PYTHON_DOWNLOADS=0

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project

COPY . /app

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-editable


FROM python:3.15-slim-trixie@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e AS runtime

RUN groupadd --system --gid 999 nonroot \
 && useradd --system --gid 999 --uid 999 --create-home nonroot \
 && install -d -o nonroot -g nonroot /app/.log /app/data

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/.config /app/.config

ARG APP_ENV=dev
ENV APP_ENV=$APP_ENV
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

USER nonroot

CMD ["DISTRIBUTION-NAME"]
