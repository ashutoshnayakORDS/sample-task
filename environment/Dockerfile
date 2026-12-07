FROM python:3.11-slim@sha256:07d4824036af339fa1b6ef769cc99d9c10a141769538b52b3b597c84f7a7b535

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 1000 runner

WORKDIR /app
ENV OMP_NUM_THREADS=1

COPY --chown=runner:runner requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=runner:runner workspace/PROBLEM.md /app/PROBLEM.md
COPY --chown=runner:runner workspace/examples.py /app/examples.py
COPY --chown=runner:runner workspace/problem.py /app/problem.py
COPY --chown=runner:runner workspace/starter.py /app/starter.py
COPY --chown=runner:runner workspace/instances/ /app/instances/

RUN mkdir -p /app/submission && chown runner:runner /app/submission
USER runner

CMD ["bash"]

