FROM python:3.11-slim@sha256:07d4824036af339fa1b6ef769cc99d9c10a141769538b52b3b597c84f7a7b535

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 1000 codex

WORKDIR /app
ENV OMP_NUM_THREADS=1

COPY --chown=codex:codex requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=codex:codex workspace/PROBLEM.md /app/PROBLEM.md
COPY --chown=codex:codex workspace/examples.py /app/examples.py
COPY --chown=codex:codex workspace/problem.py /app/problem.py
COPY --chown=codex:codex workspace/starter.py /app/starter.py
COPY --chown=codex:codex workspace/instances/ /app/instances/

RUN mkdir -p /app/submission && chown codex:codex /app/submission
USER codex

CMD ["bash"]

