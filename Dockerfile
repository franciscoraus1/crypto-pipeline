FROM apache/airflow:3.3.0

RUN pip install --no-cache-dir \
    "apache-airflow==3.3.0" \
    pandas \
    requests \
    python-dotenv \
    pyarrow
