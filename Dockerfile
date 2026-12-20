# CF-8: Airflow image with the pipeline's Python packages, plus dbt in its own virtualenv
# (keeping dbt separate avoids dependency clashes with Airflow's own packages).
FROM apache/airflow:3.3.2

COPY requirements-airflow.txt /tmp/requirements-airflow.txt
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" -r /tmp/requirements-airflow.txt

RUN python -m venv /home/airflow/dbt-venv \
 && /home/airflow/dbt-venv/bin/pip install --no-cache-dir dbt-core==1.11.17 dbt-postgres==1.11.0