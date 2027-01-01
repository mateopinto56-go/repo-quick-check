FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a
LABEL org.opencontainers.image.source="https://github.com/mateopinto56-go/repo-quick-check"
LABEL org.opencontainers.image.licenses="MIT"
COPY repo_quick_check.py /app/repo_quick_check.py
RUN useradd --system --no-create-home app
USER app
ENTRYPOINT ["python", "/app/repo_quick_check.py"]
