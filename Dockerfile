FROM python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1

ENV PYTHONUTF8=1 \
    PYTHONHASHSEED=0 \
    PYTHONDONTWRITEBYTECODE=1 \
    LANG=C.UTF-8 \
    TZ=UTC \
    PIP_NO_CACHE_DIR=1 \
    MPLCONFIGDIR=/tmp/nakshabench-mpl \
    OPENBLAS_NUM_THREADS=1

WORKDIR /app
COPY requirements.txt /app/requirements.txt
COPY constraints-docker.txt /app/constraints-docker.txt
RUN python -m pip install --only-binary=:all: -c /app/constraints-docker.txt -r /app/requirements.txt setuptools wheel

RUN groupadd --gid 10001 benchmark \
    && useradd --uid 10001 --gid 10001 --create-home benchmark
COPY --chown=benchmark:benchmark . /app
RUN python -m pip install --no-build-isolation --no-deps /app \
    && chown benchmark:benchmark /app

USER benchmark
ENTRYPOINT ["nakshabench"]
CMD ["selftest"]
