import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4


class Historico:
    def __init__(self, arquivo):
        self.arquivo = Path(arquivo)
        self.arquivo.parent.mkdir(parents=True, exist_ok=True)
        with self.transacao() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS sessao(
              id TEXT PRIMARY KEY, modo TEXT, inicio TEXT DEFAULT CURRENT_TIMESTAMP, texto TEXT, versao INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS mensagem(
              id INTEGER PRIMARY KEY, sessao TEXT REFERENCES sessao ON DELETE CASCADE,
              instante TEXT DEFAULT CURRENT_TIMESTAMP, pergunta TEXT, intencao TEXT, resposta TEXT, fonte TEXT);
            CREATE TABLE IF NOT EXISTS proposta(
              id TEXT PRIMARY KEY, sessao TEXT REFERENCES sessao ON DELETE CASCADE,
              versao INTEGER, estado TEXT, payload TEXT, tarefa TEXT);
            CREATE UNIQUE INDEX IF NOT EXISTS uma_ativa ON proposta(sessao,versao)
              WHERE estado IN ('pendente','entregue','aguardando_confirmacao_do_receptor');
            CREATE TABLE IF NOT EXISTS receptor(acao_id TEXT PRIMARY KEY, tarefa_id TEXT, dados TEXT);
            """)

    @contextmanager
    def transacao(self):
        db = sqlite3.connect(self.arquivo, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def abrir(self, modo):
        chave = str(uuid4())
        with self.transacao() as db:
            db.execute("INSERT INTO sessao(id,modo) VALUES(?,?)", (chave, modo))
        return chave

    def buscar(self, chave):
        with self.transacao() as db:
            s = db.execute("SELECT * FROM sessao WHERE id=?", (chave,)).fetchone()
            if not s:
                raise LookupError("Sessão não encontrada.")
            mensagens = db.execute(
                "SELECT * FROM mensagem WHERE sessao=? ORDER BY id", (chave,)
            )
            acoes = db.execute(
                "SELECT * FROM proposta WHERE sessao=? ORDER BY rowid", (chave,)
            )
            return dict(s) | {
                "mensagens": [dict(l) for l in mensagens],
                "acoes": [
                    dict(l) | {"payload": json.loads(l["payload"])} for l in acoes
                ],
            }

    def excluir(self, chave):
        with self.transacao() as db:
            db.execute(
                "DELETE FROM receptor WHERE acao_id IN (SELECT id FROM proposta WHERE sessao=?)",
                (chave,),
            )
            db.execute("DELETE FROM sessao WHERE id=?", (chave,))

    def atualizar(self, chave, texto):
        with self.transacao() as db:
            sessao = db.execute("SELECT * FROM sessao WHERE id=?", (chave,)).fetchone()
            if not sessao:
                raise LookupError("Sessão ausente.")
            if sessao["texto"] == texto:
                return
            db.execute(
                "UPDATE proposta SET estado='invalidada' WHERE sessao=? AND estado='pendente'",
                (chave,),
            )
            db.execute(
                "UPDATE sessao SET texto=?,versao=versao+1 WHERE id=?", (texto, chave)
            )
