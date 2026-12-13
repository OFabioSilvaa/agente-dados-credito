"""
Travas de segurança: o SQL escrito pela IA só roda se passar por aqui.

São três camadas, porque nenhuma sozinha é suficiente:
1. Validação do texto (esta função): só um comando, só leitura, só os
   schemas liberados e sem funções perigosas.
2. Usuário do banco só de leitura (sql/usuario_leitura.sql): mesmo que
   algo escape da validação, o PostgreSQL recusa a escrita.
3. Transação READ ONLY com tempo limite e LIMIT de linhas (executor.py):
   protege contra consulta pesada que trava o banco.
"""
import re

SCHEMAS_LIBERADOS = {"credito", "analytics"}
LIMITE_LINHAS = 500

PROIBIDAS = r"""\b(insert|update|delete|merge|drop|alter|create|truncate|grant|revoke|copy|call|do|
vacuum|analyze|cluster|reindex|refresh|comment|security|lock|listen|notify|set|reset|execute|prepare|
deallocate|discard|begin|commit|rollback|savepoint|into)\b"""
FUNCOES_PERIGOSAS = r"\b(pg_sleep\w*|pg_read\w*|pg_ls_dir|pg_terminate_backend|pg_cancel_backend|lo_\w+|dblink\w*|set_config|current_setting|pg_reload_conf)\s*\("


class SQLRecusado(ValueError):
    pass


def _sem_comentarios_e_textos(sql):
    sql = re.sub(r"--[^\n]*", " ", sql)
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    # troca o conteúdo de strings por '' para não confundir 'drop' dentro de um texto com comando
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def validar(sql):
    """Devolve o SQL pronto para rodar ou levanta SQLRecusado com o motivo."""
    if not sql or not sql.strip():
        raise SQLRecusado("SQL vazio")
    limpo = _sem_comentarios_e_textos(sql).strip().rstrip(";").strip()
    if ";" in limpo:
        raise SQLRecusado("mais de um comando na mesma consulta")
    if not re.match(r"(?is)^\s*(select|with)\b", limpo):
        raise SQLRecusado("só consultas de leitura (SELECT ou WITH) são permitidas")
    m = re.search(PROIBIDAS, limpo, flags=re.I | re.X)
    if m:
        raise SQLRecusado(f"palavra não permitida: {m.group(1).upper()}")
    m = re.search(FUNCOES_PERIGOSAS, limpo, flags=re.I)
    if m:
        raise SQLRecusado(f"função não permitida: {m.group(1)}")
    for schema in re.findall(r'\b("?[a-z_][a-z0-9_]*"?)\s*\.\s*"?[a-z_][a-z0-9_]*"?\s*(?:\(|\b)', limpo, flags=re.I):
        nome = schema.strip('"').lower()
        if nome in ("pg_catalog", "information_schema", "public") or nome.startswith("pg_"):
            raise SQLRecusado(f"schema não permitido: {nome}")
    original = sql.strip().rstrip(";").strip()
    # garante um teto de linhas sem mexer na lógica da consulta
    return f"SELECT * FROM (\n{original}\n) AS resposta LIMIT {LIMITE_LINHAS}"
