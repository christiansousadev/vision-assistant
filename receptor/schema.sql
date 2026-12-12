CREATE TABLE tarefas (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 acao_id uuid UNIQUE NOT NULL,
 dados jsonb NOT NULL,
 criada_em timestamptz NOT NULL DEFAULT now()
);
