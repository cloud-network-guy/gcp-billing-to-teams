ARG IMAGE=python
ARG IMAGE_TAG="3.14.6-slim"
FROM ${IMAGE}:${IMAGE_TAG}
WORKDIR /tmp
COPY ./pyproject.toml ./
RUN pip install --upgrade pip && pip install . --break-system-packages
ARG TARGET_PROJECT_ID=""
ARG BQ_DATASET=""
ARG BQ_TABLE=""
#ENV GOOGLE_APPLICATION_CREDENTIALS=""
COPY *.py /opt/
#CMD ["python3", "/opt/main.py"]
CMD ["pip3", "list"]

