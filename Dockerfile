FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
LABEL org.opencontainers.image.source="https://github.com/mateopinto56-go/repo-quick-check"
LABEL org.opencontainers.image.licenses="MIT"
COPY repo_quick_check.py /app/repo_quick_check.py
RUN useradd --system --no-create-home app
USER app
ENTRYPOINT ["python", "/app/repo_quick_check.py"]
