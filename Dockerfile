FROM python:3.12-slim
LABEL org.opencontainers.image.source="https://github.com/mateopinto56-go/repo-quick-check"
LABEL org.opencontainers.image.licenses="MIT"
COPY repo_quick_check.py /app/repo_quick_check.py
RUN useradd --system --no-create-home app
USER app
ENTRYPOINT ["python", "/app/repo_quick_check.py"]
