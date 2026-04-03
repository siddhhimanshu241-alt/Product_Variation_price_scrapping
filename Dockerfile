# Align base image tag with your pinned Playwright version when possible.
FROM mcr.microsoft.com/playwright/python:v1.49.0-jammy

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir . \
    && playwright install chromium

USER pwuser

ENTRYPOINT ["python", "-m", "product_scraper"]
CMD ["--help"]
