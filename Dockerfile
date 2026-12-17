FROM python:3.12-slim
WORKDIR /app
COPY impact.py .
COPY examples/ examples/
ENTRYPOINT ["python", "impact.py"]
CMD ["examples/before", "examples/after"]
