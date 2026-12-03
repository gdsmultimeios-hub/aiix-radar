"""Aplica migrations pendentes em ordem e registra em public.schema_migrations.
Uso: python db/migrate.py postgresql://postgres:SENHA@host:5432/aiix"""
import sys
from pathlib import Path

import psycopg

url = sys.argv[1]
with psycopg.connect(url, autocommit=True) as c:
    c.execute("CREATE TABLE IF NOT EXISTS public.schema_migrations (arquivo text PRIMARY KEY, aplicado_em timestamptz DEFAULT now())")
    feitas = {r[0] for r in c.execute("SELECT arquivo FROM public.schema_migrations").fetchall()}
    for f in sorted((Path(__file__).parent / "migrations").glob("*.sql")):
        if f.name in feitas:
            continue
        print("Aplicando", f.name)
        with c.transaction():
            c.execute(f.read_text())
            c.execute("INSERT INTO public.schema_migrations (arquivo) VALUES (%s)", (f.name,))
print("Migrations em dia.")
