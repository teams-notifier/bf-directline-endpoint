#!/bin/bash

export OTEL_PYTHON_EXCLUDED_URLS=${OTEL_PYTHON_EXCLUDED_URLS:-healthz}
# Logs are collected from stdout; exporting them over OTLP too ships every line twice.
export OTEL_LOGS_EXPORTER=${OTEL_LOGS_EXPORTER:-none}

opentelemetry-instrument \
    --traces_exporter otlp \
    --metrics_exporter otlp \
    --service_name notifier-bfdl-api \
    ./app.py
