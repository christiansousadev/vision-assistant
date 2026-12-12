# VisionAssistant

[![Read in English](docs/readme-en.svg)](README.md)

Confira um pedido de compras por imagem, texto ou voz. O assistente lê os itens, calcula o total em centavos e apresenta os valores para revisão antes de enviar uma tarefa. O exemplo PC-350 tem três linhas que somam **R$ 350,00**. Na segunda versão, o total impresso é R$ 365,00.

![Pedido fictício em conferência e proposta para revisão](docs/demo.gif)

[Vídeo com OCR e n8n locais, legendado](docs/revisao.mp4) · [Preparar voz, câmera e modelos](modelos/README.pt-BR.md)

## Executar sem equipamentos

No PowerShell, dentro deste repositório, use Python 3.11 ou 3.12.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m vision_assistant demo
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m vision_assistant servir --modo demo
~~~

Abra [127.0.0.1:8140](http://127.0.0.1:8140). A página começa com o pedido divergente. Selecione **Ler pedido**, depois **Criar revisão**. Confira o valor e escolha **Confirmar envio** ou **Cancelar**. A entrega simulada devolve um código iniciado por `SIM-`. Trocar a imagem após a leitura abre outra sessão para separar os documentos. Use o seletor superior para recuperar uma conversa.

Experimente também **Calculadora → Descrever** e o **PC-350 original**. A descrição de objeto, a transcrição do documento e o receptor são simulados no modo de demonstração. O cálculo, o banco de dados e as transições da proposta são executados pela aplicação.

### O que conferir no resultado

O comando `demo` cria um banco temporário, reproduz o [roteiro](dados/exemplo/sessao.jsonl) e grava `saida/demo/historico.json` e `saida/demo/resumo.json`. Compare o resumo com a [referência](esperado/sessao.json). Duas confirmações da mesma proposta devem resultar em uma tarefa. Antes da primeira confirmação, o receptor deve estar vazio.

| Linha | Quantidade | Valor unitário | Subtotal |
|---|---:|---:|---:|
| Caixa organizadora | 2 | R$ 80,00 | R$ 160,00 |
| Suporte de mesa | 3 | R$ 50,00 | R$ 150,00 |
| Cabo de dados | 2 | R$ 20,00 | R$ 40,00 |

![Tela de conferência do documento com os valores propostos e o destino](docs/tela.png)

Abra **Conferir ou corrigir texto**, troque o último preço por `25,00` e clique em **Recalcular pelo texto**. O novo total é R$ 360,00 e a diferença cai para R$ 5,00. A proposta pendente anterior é invalidada. Para gerar novas imagens a partir dos arquivos `.txt`, execute `.\.venv\Scripts\python.exe scripts/gerar_exemplos.py`.

## Usar o n8n e o PostgreSQL

O modo local aceita texto sem precisar de câmera ou modelos. Encerre o servidor de demonstração com Ctrl+C e, com o Docker ativo, execute os comandos abaixo.

~~~powershell
docker compose up -d --build --wait
.\.venv\Scripts\python.exe -m vision_assistant diagnostico
.\.venv\Scripts\python.exe -m vision_assistant servir --modo local
~~~

O Compose cria uma instância dedicada, importa o [fluxo](workflows/revisar-pedido.json) e o publica durante a inicialização. Espere o n8n ficar saudável. A primeira execução faz migrações e pode levar vários minutos. Se necessário, verifique `docker compose ps` e `docker compose logs --tail 30 n8n`. O endpoint de produção é `http://127.0.0.1:5740/webhook/revisar-pedido`. A credencial do banco é fictícia e se destina exclusivamente a este ambiente local. O PostgreSQL fica na rede do Compose.

1. Cole o [texto de teste](dados/exemplo/pedido-350-divergente.txt) na área de correção e recalcule. Com OCR instalado, abra a [imagem](dados/exemplo/pedido-350-divergente.png) e use **Ler pedido**.
2. Clique em **Criar revisão** e confira o destino n8n. Confirme para obter um código `REV-`.
3. Em caso de falha na resposta, **Tentar novamente** conserva a mesma chave. O receptor compara o conteúdo com o registro existente e devolve o identificador original.
4. Verifique o banco em outro terminal. Para encerrar, pare o servidor com Ctrl+C e use `docker compose down`. Os volumes persistem.

~~~powershell
docker compose exec -T db psql -U demo -d tarefas -c "SELECT id, acao_id, dados FROM tarefas ORDER BY id"
~~~

## Arquitetura e limites

~~~mermaid
flowchart LR
  Q[Pergunta ou botão] --> R{Intenção}
  R -->|Descrever| V[Modelo de visão]
  R -->|Ler| O[OCR ou texto]
  O --> C[Itens e cálculo em Python]
  C --> S[Histórico SQLite]
  V --> S
  R -->|Solicitar revisão| P[Proposta do pedido conferido]
  S --> P
  P --> H{Decisão humana}
  H -->|Confirmar| N[n8n ou receptor simulado]
  H -->|Cancelar| S
  N --> T[Uma tarefa por ação]
~~~

A [API](vision_assistant/api.py) expõe a documentação interativa em [/docs](http://127.0.0.1:8140/docs). O [orquestrador](vision_assistant/orquestrador.py) separa perguntas de conteúdo visual. Só uma solicitação explícita de revisão pode propor a ação. O [leitor](vision_assistant/pedidos.py) espera `Pedido: PC-<número>`, uma linha por item no formato `Descrição 2 x 80,00` e a última linha `Total: 160,00`. Confira manualmente textos incompletos e outros formatos. Uma descrição visual pode conter erros.

O histórico da interface fica em `local/historico.sqlite`. Imagens e áudio são processados em memória. O texto reconhecido, as mensagens e os valores persistem até a exclusão da sessão. A exclusão local preserva entregas já efetuadas no n8n e no PostgreSQL. Use dados de teste, mantenha o serviço em loopback e execute o navegador na mesma máquina.

### Verificações de integração

Os dois testes opcionais exigem o idioma do [OCR](modelos/README.pt-BR.md) e o Compose ativo. O segundo grava uma tarefa de teste.

~~~powershell
$env:TESTAR_OCR = '1'
$env:TESTAR_N8N = '1'
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_integracao.py
Remove-Item Env:TESTAR_OCR, Env:TESTAR_N8N
~~~

Validação local em Windows, Python 3.12.5, CPU e navegador Edge. O Tesseract do PyMuPDF 1.26.7 reconheceu os três itens nas duas imagens sintéticas. Em uma execução, as leituras levaram 1,00 s e 0,19 s. Duas chamadas ao n8n com a mesma chave levaram 1,86 s e 1,11 s e devolveram `REV-1`. O vídeo mostra outra sessão, enviada pela interface. Esses tempos são observações locais. Câmera e microfone físicos, transcrição Whisper, síntese de voz e descrição pelo Ollama ainda precisam de validação no equipamento de uso.

---

[**Desenvolvedor Christian Sousa**](https://christiansousa.dev)
