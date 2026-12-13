"""Roda o SQL já validado no PostgreSQL, em transação só de leitura e com tempo limite."""
import os
from decimal import Decimal
from datetime import date, datetime

import psycopg


def conectar():
    return psycopg.connect(
        host=os.environ.get("PGHOST", "localhost"),
        port=os.environ.get("PGPORT", "5432"),
        user=os.environ.get("PGUSER_AGENTE", "agente_leitura"),
        password=os.environ.get("PGPASSWORD_AGENTE", "agente_leitura"),
        dbname=os.environ.get("PGDATABASE", "credito"),
        autocommit=False,
    )


def _valor(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return v


def executar(sql_validado, conexao=None, timeout_ms=15000):
    dono = conexao is None
    con = conexao or conectar()
    try:
        with con.cursor() as cur:
            cur.execute("BEGIN READ ONLY")
            cur.execute(f"SET LOCAL statement_timeout = {int(timeout_ms)}")
            cur.execute(sql_validado)
            colunas = [d.name for d in cur.description]
            linhas = [[_valor(v) for v in linha] for linha in cur.fetchall()]
        con.rollback()  # nada para gravar: só fecha a transação
        return {"colunas": colunas, "linhas": linhas}
    except Exception:
        con.rollback()
        raise
    finally:
        if dono:
            con.close()
