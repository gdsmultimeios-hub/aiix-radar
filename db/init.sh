#!/bin/sh
# Executado pelo container postgis na primeira inicialização: aplica as migrations e define senhas dos papéis.
set -e
psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "CREATE TABLE IF NOT EXISTS public.schema_migrations (arquivo text PRIMARY KEY, aplicado_em timestamptz DEFAULT now())"
for f in /docker-entrypoint-initdb.d/migrations/*.sql; do
  echo "Aplicando $f"
  psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f "$f"
  psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "INSERT INTO public.schema_migrations (arquivo) VALUES ('$(basename "$f")')"
done
psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "ALTER ROLE aiix_app PASSWORD '${AIIX_APP_PASSWORD:-aiix-app-dev}'; ALTER ROLE aiix_etl PASSWORD '${AIIX_ETL_PASSWORD:-aiix-etl-dev}';"
