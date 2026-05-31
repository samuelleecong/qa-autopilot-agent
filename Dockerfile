FROM mcr.microsoft.com/playwright/python:v1.57.0-noble

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY examples ./examples
COPY docs ./docs

RUN pip install --no-cache-dir -e ".[dev,agent,api-fuzz]"

ENTRYPOINT ["qa-agent"]
CMD ["doctor"]

