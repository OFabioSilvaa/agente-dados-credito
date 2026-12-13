-- Usuário que o agente usa para consultar o banco: só enxerga e só lê.
-- Rode uma vez, conectado como postgres, no banco "credito":
--   psql -U postgres -d credito -f sql/usuario_leitura.sql
-- Troque a senha antes de usar fora do seu computador.

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'agente_leitura') THEN
        CREATE ROLE agente_leitura LOGIN PASSWORD 'agente_leitura';
    END IF;
END $$;

REVOKE ALL ON DATABASE credito FROM agente_leitura;
GRANT CONNECT ON DATABASE credito TO agente_leitura;
GRANT USAGE ON SCHEMA credito, analytics TO agente_leitura;
GRANT SELECT ON ALL TABLES IN SCHEMA credito, analytics TO agente_leitura;
REVOKE ALL ON SCHEMA public FROM agente_leitura;

-- toda sessão desse usuário já nasce só de leitura e com tempo limite
ALTER ROLE agente_leitura SET default_transaction_read_only = on;
ALTER ROLE agente_leitura SET statement_timeout = '15s';
