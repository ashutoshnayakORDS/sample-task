FROM python:3.11-slim@sha256:07d4824036af339fa1b6ef769cc99d9c10a141769538b52b3b597c84f7a7b535

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential util-linux \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /tests
ENV OMP_NUM_THREADS=1

RUN mkdir -p /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . /tests/
# The candidate needs only the worker entry point, never fixtures or anchors.
RUN chown -R root:root /tests \
    && chmod -R go-rwx /tests \
    && chmod 711 /tests \
    && chmod 644 /tests/execute_solver.py
CMD ["bash", "test.sh"]
