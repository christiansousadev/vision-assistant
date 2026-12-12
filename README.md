# VisionAssistant · Purchase order review

[![Ler em português (PT-BR)](docs/readme-pt-br.svg)](README.pt-BR.md)

Ask a question about an image, type the order details or dictate a request. VisionAssistant reads the line items, adds them in integer cents and lets the operator review the proposed task before anything is sent.

Order **PC-350** contains three lines totaling **R$ 350.00**. One copy prints R$ 365.00. The sample shows where that R$ 15.00 discrepancy comes from and how a repeated confirmation still produces a single task.

![A synthetic purchase order, its calculated total and a review request awaiting approval](docs/demo.gif)

[Watch the local OCR and n8n integration](docs/revisao.mp4) · [Set up devices and models](modelos/README.md)

## Try it without hardware

Run the following in PowerShell from the repository root with Python 3.11 or 3.12.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m vision_assistant demo
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m vision_assistant servir --modo demo
~~~

Open [the review page](http://127.0.0.1:8140). It starts with the inconsistent order. Click **Ler pedido** to read it, then **Criar revisão** to propose a task. Check the amounts before choosing **Confirmar envio** or **Cancelar**. The simulated receiver returns an ID beginning with `SIM-`. Selecting a different image after reading starts a separate session. Use the top selector to revisit earlier conversations.

Try **Calculadora → Descrever** and the original PC-350 as well. Demo mode simulates scene description, OCR output and the receiver. Python runs the arithmetic, database operations and transitions between proposal states.

### Verify the amounts and delivery

The `demo` command creates a temporary database, plays the [sample script](dados/exemplo/sessao.jsonl) and writes `saida/demo/historico.json` and `saida/demo/resumo.json`. Compare the summary with the [reference](esperado/sessao.json). Expect zero deliveries before confirmation and one task after confirming the same proposal twice.

| Item | Quantity | Unit price | Subtotal |
|---|---:|---:|---:|
| Storage box | 2 | R$ 80.00 | R$ 160.00 |
| Desk stand | 3 | R$ 50.00 | R$ 150.00 |
| Data cable | 2 | R$ 20.00 | R$ 40.00 |

![Operator view of the document alongside the proposed amounts and destination](docs/tela.png)

Open **Conferir ou corrigir texto**, change the final unit price to `25,00` and click **Recalcular pelo texto**. The sum becomes R$ 360.00 and the discrepancy drops to R$ 5.00. Recalculation invalidates the previous pending proposal. Regenerate the sample images from the text files with `.\.venv\Scripts\python.exe scripts/gerar_exemplos.py`.

## Send a task to local n8n and PostgreSQL

Local mode accepts typed orders without a camera or models. Stop the demo server with Ctrl+C and run these commands with Docker active.

~~~powershell
docker compose up -d --build --wait
.\.venv\Scripts\python.exe -m vision_assistant diagnostico
.\.venv\Scripts\python.exe -m vision_assistant servir --modo local
~~~

Compose starts a dedicated instance, imports the [workflow](workflows/revisar-pedido.json) and publishes it during startup. Wait for n8n to become healthy. Initial migrations may take several minutes. Check `docker compose ps` and `docker compose logs --tail 30 n8n` if needed. The active webhook is `http://127.0.0.1:5740/webhook/revisar-pedido`. The database credentials are examples for local use only. PostgreSQL stays inside the Compose network.

1. Paste the [test order](dados/exemplo/pedido-350-divergente.txt) into the correction area and recalculate. If OCR is installed, open the [sample image](dados/exemplo/pedido-350-divergente.png) and select **Ler pedido**.
2. Select **Criar revisão**, check that n8n is the destination and confirm. The receiver returns an ID beginning with `REV-`.
3. If the response is lost, **Tentar novamente** reuses the same key. The receiver compares the payload with the saved record and returns the original identifier.
4. Check the database from a second terminal. Stop the application with Ctrl+C and run `docker compose down`. The volumes persist.

~~~powershell
docker compose exec -T db psql -U demo -d tarefas -c "SELECT id, acao_id, dados FROM tarefas ORDER BY id"
~~~

## Architecture and data handling

~~~mermaid
flowchart LR
  Q[Question or button] --> R{Intent}
  R -->|Describe| V[Vision model]
  R -->|Read| O[OCR or text]
  O --> C[Line items and Python arithmetic]
  C --> S[SQLite history]
  V --> S
  R -->|Request review| P[Order review proposal]
  S --> P
  P --> H{Human decision}
  H -->|Confirm| N[n8n or simulated receiver]
  H -->|Cancel| S
  N --> T[One task per action]
~~~

The [API](vision_assistant/api.py) provides [interactive documentation](http://127.0.0.1:8140/docs). The [router](vision_assistant/orquestrador.py) separates user requests from document content. Only an explicit review request can propose an action. The [parser](vision_assistant/pedidos.py) expects `Pedido: PC-<number>`, items such as `Descrição 2 x 80,00` and a final line such as `Total: 160,00`. Check incomplete text and other formats manually. Visual descriptions can be inaccurate.

The web app keeps history in `local/historico.sqlite`. Images and audio are processed in memory. Recognized text, messages and amounts remain until the session is deleted. Deleting a local session preserves tasks already sent to n8n and PostgreSQL. Use test data, keep the service on loopback and run the browser on the same machine.

## Integration checks

The OCR test needs [Portuguese language data](modelos/README.md). The second test needs the Compose services and writes one test task.

~~~powershell
$env:TESTAR_OCR = '1'
$env:TESTAR_N8N = '1'
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_integracao.py
Remove-Item Env:TESTAR_OCR, Env:TESTAR_N8N
~~~

On Windows with Python 3.12.5, CPU processing and Edge, Tesseract through PyMuPDF 1.26.7 read all three lines in both synthetic images. In one run, the reads took 1.00 s and 0.19 s. Two n8n calls with one key took 1.86 s and 1.11 s and returned `REV-1` both times. The video shows a separate browser session. These timings are local observations. Physical camera and microphone input, Whisper transcription, speech synthesis and Ollama descriptions still require validation on the target machine.

---

[**Developer Christian Sousa**](https://christiansousa.dev)
