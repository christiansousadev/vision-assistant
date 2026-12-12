"use strict";
const el = id => document.getElementById(id);
const moeda = valor => (valor / 100).toLocaleString("pt-BR", {style:"currency", currency:"BRL"});
let sessao, imagem, alterado, ocupado = false;

async function pedir(url, corpo, metodo = corpo ? "POST" : "GET") {
  const r = await fetch(url, {
    method:metodo,
    headers:{"Content-Type":"application/json"},
    body:JSON.stringify(corpo)
  });
  if (r.headers.get("content-type")?.includes("image/")) return r.blob();
  const dados = await r.json();
  if (!r.ok) throw new Error(typeof dados.detail === "string" ? dados.detail : "Confira os dados enviados.");
  return dados;
}

async function executar(fn) {
  if (ocupado) return;
  ocupado = true;
  el("erro").hidden = true;
  el("estado").textContent = "Processando…";
  const travas = document.querySelectorAll("button:not(#parar),select,input,textarea");
  travas.forEach(b => b.disabled = true);
  try {
    await fn();
  } catch (e) {
    el("erro").textContent = e.message;
    el("erro").hidden = false;
  } finally {
    ocupado = false;
    travas.forEach(b => b.disabled = false);
    el("estado").textContent = "Pronto";
  }
}

function mostrar(url) {
  el("quadro").hidden = !url;
  el("vazio").hidden = !!url;
  if (url) el("quadro").src = url;
  else el("quadro").removeAttribute("src");
}
function incluir(pai, tipo, texto, classe = "") {
  const elemento = document.createElement(tipo);
  elemento.textContent = texto;
  elemento.className = classe;
  pai.append(elemento);
  return elemento;
}
function desenhar() {
  const lista = el("historico");
  lista.replaceChildren();
  if (!sessao.mensagens.length) {
    incluir(lista, "p", "Selecione um documento e clique em Ler pedido. Vou conferir os valores de cada linha e comparar a soma com o total impresso.");
  }
  for (const m of sessao.mensagens) {
    incluir(lista, "p", m.pergunta, "pergunta");
    incluir(incluir(lista,"p",m.resposta), "small", m.fonte);
  }
  const painel = el("proposta");
  painel.replaceChildren();
  const proposta = sessao.acoes.at(-1);
  const revisado = !alterado && sessao.texto && sessao.texto === el("texto").value.trim();
  el("revisar").hidden = !revisado;
  if (proposta && proposta.versao === sessao.versao && revisado) {
    const {estado, payload:p, id, tarefa} = proposta;
    const destino = sessao.modo === "demo" ? "receptor simulado" : "n8n local";
    incluir(painel, "b", "Revisão de " + p.pedido + " → " + destino);
    incluir(painel, "p", "Declarado " + moeda(p.declarado) + " · Calculado " + moeda(p.calculado) + " · Diferença " + moeda(p.diferenca));
    if (estado === "entregue" || estado === "cancelada") {
      incluir(painel,"b",tarefa ? "Tarefa recebida · " + tarefa : "Proposta cancelada");
    } else {
      const aguarda = estado !== "pendente";
      if (aguarda) incluir(painel, "p", "Sem resposta do receptor. Verifique o serviço e repita com o mesmo identificador.");
      incluir(painel,"button",aguarda ? "Tentar novamente" : "Confirmar envio","principal").onclick = () => decidir(id,"confirmar");
      if (!aguarda) incluir(painel,"button","Cancelar").onclick = () => decidir(id,"cancelar");
    }
  }
  lista.scrollTop = lista.scrollHeight;
}
async function atualizar() {
  sessao = await pedir("/sessoes/" + sessao.id);
  desenhar();
}
async function selecionar(id, manterCena = false) {
  sessao = id ? await pedir("/sessoes/" + id) : await pedir("/sessoes", {});
  const lista = el("sessoes");
  lista.replaceChildren();
  for (const s of await pedir("/sessoes")) {
    lista.add(new Option(s.inicio + " UTC · " + s.id.slice(0,4), s.id));
  }
  lista.value = sessao.id;
  const demo = sessao.modo === "demo";
  el("modo").textContent = demo ? "Demonstração · Visão, OCR e entrega simulados" : "Modo local · Dispositivos sob demanda";
  el("audio").hidden = el("local").hidden = demo;
  el("cena").hidden = !demo;
  alterado = false;
  imagem = null;
  el("texto").value = sessao.texto || "";
  el("foto").value = el("pergunta").value = "";
  el("detalhes").open = Boolean(sessao.texto);
  if (demo && !manterCena) el("cena").value = "pedido-350-divergente";
  if (sessao.mensagens.length && demo) el("cena").selectedIndex = -1;
  mostrar(demo && el("cena").value ? "/cenas/" + el("cena").value : null);
  desenhar();
}
async function carregar(blob) {
  if (!blob || blob.size > 8800000) throw new Error("Escolha uma imagem com até 8,8 MB.");
  const url = await new Promise((resolve,reject) => {
    const leitor = new FileReader();
    leitor.onload = () => resolve(leitor.result);
    leitor.onerror = reject;
    leitor.readAsDataURL(blob);
  });
  if (sessao.mensagens.length) await selecionar();
  imagem = url.split(",")[1];
  mostrar(url);
  el("texto").value = "";
  alterado = false;
  desenhar();
}
function perguntar(pergunta, peloTexto = false) {
  executar(async () => {
    if (alterado && !peloTexto) throw new Error("Recalcule pelo texto antes de prosseguir.");
    const envio = {pergunta, cena:el("cena").hidden ? null : el("cena").value || null, imagem};
    if (peloTexto) envio.texto = el("texto").value;
    const r = await pedir("/sessoes/" + sessao.id + "/perguntas", envio);
    el("pergunta").value = "";
    alterado = false;
    sessao = await pedir("/sessoes/" + sessao.id);
    el("texto").value = sessao.texto || "";
    if (r.pedido) el("detalhes").open = false;
    desenhar();
  });
}
function decidir(id, opcao) {
  executar(async () => {
    await pedir("/acoes/" + id + "/" + opcao, {sessao_id:sessao.id});
    await atualizar();
  });
}
el("cena").onchange = () => executar(async () => {
  if (sessao.mensagens.length || alterado) await selecionar(null, true);
  else mostrar("/cenas/" + el("cena").value);
});
el("sessoes").onchange = () => executar(() => selecionar(el("sessoes").value));
el("nova").onclick = () => executar(() => selecionar());
el("apagar").onclick = () => executar(async () => {
  if (!confirm("Excluir o histórico local desta sessão? As tarefas já enviadas permanecem no destino.")) return;
  await pedir("/sessoes/" + sessao.id, undefined, "DELETE");
  await selecionar((await pedir("/sessoes"))[0]?.id);
});
el("texto").oninput = () => {
  alterado = el("texto").value.trim() !== (sessao.texto || "");
  desenhar();
};
el("recalcular").onclick = () => perguntar("Confira o total", true);
document.querySelectorAll("[data-p]").forEach(b => b.onclick = () => perguntar(b.dataset.p));
document.querySelector("form").onsubmit = e => {
  e.preventDefault();
  perguntar(el("pergunta").value);
};
el("foto").onchange = e => executar(() => carregar(e.target.files[0]));
el("camera").onclick = () => executar(async () => carregar(await pedir("/capturar", {})));
el("ouvir").onclick = () => executar(async () => {
  el("parar").hidden = false;
  el("estado").textContent = "Gravando · até 10 s";
  try { el("pergunta").value = (await pedir("/ouvir", {})).texto; }
  finally { el("parar").hidden = true; }
});
el("parar").onclick = () => pedir("/parar", {});
el("falar").onclick = () => executar(async () => {
  const resposta = sessao.mensagens.at(-1)?.resposta;
  if (resposta) await pedir("/falar", {pergunta:resposta.slice(0,600)});
});
executar(() => selecionar());
