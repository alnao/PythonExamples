// Frontend della biblioteca: usa solo le API REST di app/main.py (stessa origine, nessuna libreria oltre Bootstrap).
"use strict";

const PAGINA = 10; // libri per pagina (parametri limit/offset di GET /libri)
const stato = { offset: 0, autori: [] };

const $ = (id) => document.getElementById(id);
const euro = new Intl.NumberFormat("it-IT", { style: "currency", currency: "EUR" });

// ogni testo che arriva dal database passa da esc() prima di finire nell'HTML
function esc(valore) {
  return String(valore ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

function data(iso) {
  if (!iso) return "-";
  const [anno, mese, giorno] = iso.split("-");
  return `${giorno}/${mese}/${anno}`;
}

function rigaVuota(colonne, testo) {
  return `<tr><td colspan="${colonne}" class="text-center text-body-secondary py-4">${esc(testo)}</td></tr>`;
}

// ---------- chiamate alle API ----------

async function api(metodo, url, corpo) {
  const opzioni = { method: metodo, headers: {} };
  if (corpo !== undefined) {
    opzioni.headers["Content-Type"] = "application/json";
    opzioni.body = JSON.stringify(corpo);
  }
  const risposta = await fetch(url, opzioni);
  if (risposta.status === 204) return null;
  const dati = await risposta.json().catch(() => null);
  if (!risposta.ok) throw new Error(messaggioErrore(risposta.status, dati));
  return dati;
}

// 422 = validazione Pydantic (lista di errori), 404/409 = {"detail": ..., "db": ...}
function messaggioErrore(status, dati) {
  const dettaglio = dati?.detail;
  if (Array.isArray(dettaglio)) {
    return dettaglio.map((e) => `${e.loc.filter((x) => x !== "body").join(".")}: ${e.msg}`).join("; ");
  }
  let messaggio = typeof dettaglio === "string" ? dettaglio : `Errore HTTP ${status}`;
  if (dati?.db) messaggio += ` (${dati.db})`;
  return `${status} - ${messaggio}`;
}

function notifica(testo, tipo = "success") {
  const toast = document.createElement("div");
  toast.className = `toast align-items-center text-bg-${tipo} border-0`;
  toast.setAttribute("role", "alert");
  toast.innerHTML = `<div class="d-flex"><div class="toast-body"></div>
    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div>`;
  toast.querySelector(".toast-body").textContent = testo;
  $("notifiche").append(toast);
  toast.addEventListener("hidden.bs.toast", () => toast.remove());
  new bootstrap.Toast(toast, { delay: tipo === "danger" ? 8000 : 4000 }).show();
}

// esegue un'azione e mostra l'eventuale errore delle API; restituisce true se è andata a buon fine
async function prova(azione) {
  try {
    await azione();
    return true;
  } catch (errore) {
    notifica(errore.message, "danger");
    return false;
  }
}

// ---------- statistiche e categorie ----------

async function caricaStatistiche() {
  const s = await api("GET", "/statistiche");
  $("st-libri").textContent = s.libri;
  $("st-autori").textContent = s.autori;
  $("st-prestiti").textContent = s.prestiti_aperti;
  $("st-valore").textContent = euro.format(Number(s.valore_catalogo));
  $("st-prolifico").textContent = s.autore_piu_prolifico ?? "-";

  const categorie = Object.entries(s.libri_per_categoria);
  const scelta = $("f-categoria").value;
  $("f-categoria").innerHTML = '<option value="">tutte</option>' + categorie
    .map(([nome]) => `<option value="${esc(nome)}">${esc(nome)}</option>`).join("");
  $("f-categoria").value = categorie.some(([nome]) => nome === scelta) ? scelta : "";
  $("lista-categorie").innerHTML = categorie.map(([nome]) => `<option value="${esc(nome)}">`).join("");
  $("badge-categorie").innerHTML = categorie.map(([nome, numero]) => `
    <button type="button" class="btn btn-sm btn-outline-secondary" data-categoria="${esc(nome)}">
      ${esc(nome)} <span class="badge text-bg-secondary">${numero}</span></button>`).join("");
}

// ---------- autori ----------

async function caricaAutori() {
  stato.autori = await api("GET", "/autori");
  $("tabella-autori").innerHTML = stato.autori.length ? stato.autori.map((a) => `
    <tr>
      <td>${esc(a.cognome)}</td><td>${esc(a.nome)}</td><td>${data(a.nato_il)}</td>
      <td class="text-end"><button class="btn btn-link p-0" data-libri-autore="${a.id}" title="Mostra i libri nel catalogo">${a.numero_libri}</button></td>
      <td class="text-end"><button class="btn btn-sm btn-outline-danger" data-elimina-autore="${a.id}" title="Elimina"><i class="bi bi-trash"></i></button></td>
    </tr>`).join("") : rigaVuota(5, "Nessun autore");

  const opzioni = stato.autori
    .map((a) => `<option value="${a.id}">${esc(a.cognome)} ${esc(a.nome)}</option>`).join("");
  const scelto = $("f-autore").value;
  $("f-autore").innerHTML = '<option value="">tutti</option>' + opzioni;
  $("f-autore").value = stato.autori.some((a) => String(a.id) === scelto) ? scelto : "";
  $("l-autore").innerHTML = opzioni;
}

// ---------- libri ----------

function parametriRicerca() {
  const parametri = new URLSearchParams({ limit: PAGINA, offset: stato.offset });
  const filtri = { q: $("f-q").value.trim(), categoria: $("f-categoria").value, autore_id: $("f-autore").value, anno_da: $("f-anno").value };
  for (const [nome, valore] of Object.entries(filtri)) {
    if (valore) parametri.set(nome, valore); // l'API aggiunge il WHERE solo per i filtri valorizzati
  }
  return parametri;
}

async function caricaLibri() {
  const libri = await api("GET", "/libri?" + parametriRicerca());
  $("tabella-libri").innerHTML = libri.length ? libri.map((l) => `
    <tr>
      <td><a href="#" data-dettaglio="${l.id}">${esc(l.titolo)}</a></td>
      <td>${esc(l.autore.nome)} ${esc(l.autore.cognome)}</td>
      <td>${l.anno}</td>
      <td>${l.categorie.map((c) => `<span class="badge rounded-pill text-bg-info me-1">${esc(c.nome)}</span>`).join("")}</td>
      <td class="text-end">${l.copie}</td>
      <td class="text-end">${euro.format(Number(l.prezzo))}</td>
      <td class="text-end"><button class="btn btn-sm btn-outline-primary" data-presta="${l.id}" data-titolo="${esc(l.titolo)}" title="Presta"><i class="bi bi-box-arrow-right"></i></button></td>
    </tr>`).join("") : rigaVuota(7, "Nessun libro trovato");

  $("pag-prec").disabled = stato.offset === 0;
  $("pag-succ").disabled = libri.length < PAGINA;
  $("pag-info").textContent = libri.length
    ? `libri ${stato.offset + 1}-${stato.offset + libri.length}` : "";
}

async function mostraDettaglio(id) {
  const [libro, copie] = await Promise.all([api("GET", `/libri/${id}`), api("GET", `/libri/${id}/disponibili`)]);
  const percentuale = libro.copie ? Math.round((copie.disponibili / libro.copie) * 100) : 0;
  $("d-titolo").textContent = libro.titolo;
  $("d-corpo").innerHTML = `
    <dl class="row mb-3">
      <dt class="col-4">Autore</dt><dd class="col-8">${esc(libro.autore.nome)} ${esc(libro.autore.cognome)}</dd>
      <dt class="col-4">ISBN</dt><dd class="col-8"><code>${esc(libro.isbn)}</code></dd>
      <dt class="col-4">Anno</dt><dd class="col-8">${libro.anno}</dd>
      <dt class="col-4">Prezzo</dt><dd class="col-8">${euro.format(Number(libro.prezzo))}</dd>
      <dt class="col-4">Categorie</dt><dd class="col-8">${libro.categorie.map((c) => esc(c.nome)).join(", ") || "-"}</dd>
    </dl>
    <div class="small mb-1">Copie disponibili: <strong>${copie.disponibili}</strong> su ${libro.copie}</div>
    <div class="progress" role="progressbar"><div class="progress-bar ${copie.disponibili ? "bg-success" : "bg-danger"}" style="width: ${percentuale}%"></div></div>`;
  bootstrap.Modal.getOrCreateInstance($("modal-dettaglio")).show();
}

async function apriPrestito(id, titolo) {
  const copie = await api("GET", `/libri/${id}/disponibili`);
  $("p-libro").value = id;
  $("p-titolo").textContent = titolo;
  $("p-disponibili").textContent = `Copie disponibili: ${copie.disponibili} su ${copie.copie}`;
  $("p-utente").value = "";
  bootstrap.Modal.getOrCreateInstance($("modal-prestito")).show();
}

// ---------- prestiti ----------

async function caricaPrestiti() {
  const prestiti = await api("GET", "/prestiti" + ($("solo-aperti").checked ? "?aperti=true" : ""));
  $("tabella-prestiti").innerHTML = prestiti.length ? prestiti.map((p) => `
    <tr>
      <td>${p.id}</td>
      <td>${esc(p.libro.titolo)} <span class="text-body-secondary small">(${p.libro.anno})</span></td>
      <td>${esc(p.utente)}</td>
      <td>${data(p.preso_il)}</td>
      <td>${p.restituito_il
        ? `<span class="badge text-bg-secondary">restituito il ${data(p.restituito_il)}</span>`
        : '<span class="badge text-bg-warning">in corso</span>'}</td>
      <td class="text-end">${p.restituito_il ? "" : `<button class="btn btn-sm btn-outline-success" data-restituisci="${p.id}"><i class="bi bi-box-arrow-in-left"></i> Restituisci</button>`}</td>
    </tr>`).join("") : rigaVuota(6, "Nessun prestito");
}

// ---------- eventi ----------

function aggiornaTutto() {
  return Promise.all([caricaStatistiche(), caricaAutori(), caricaLibri(), caricaPrestiti()]);
}

$("form-filtri").addEventListener("submit", (evento) => {
  evento.preventDefault();
  stato.offset = 0;
  prova(caricaLibri);
});

$("azzera-filtri").addEventListener("click", () => {
  $("form-filtri").reset();
  stato.offset = 0;
  prova(caricaLibri);
});

$("badge-categorie").addEventListener("click", (evento) => {
  const pulsante = evento.target.closest("[data-categoria]");
  if (!pulsante) return;
  $("f-categoria").value = pulsante.dataset.categoria;
  stato.offset = 0;
  prova(caricaLibri);
});

$("pag-prec").addEventListener("click", () => {
  stato.offset = Math.max(0, stato.offset - PAGINA);
  prova(caricaLibri);
});

$("pag-succ").addEventListener("click", () => {
  stato.offset += PAGINA;
  prova(caricaLibri);
});

$("tabella-libri").addEventListener("click", (evento) => {
  const dettaglio = evento.target.closest("[data-dettaglio]");
  const presta = evento.target.closest("[data-presta]");
  if (dettaglio) {
    evento.preventDefault();
    prova(() => mostraDettaglio(dettaglio.dataset.dettaglio));
  } else if (presta) {
    prova(() => apriPrestito(presta.dataset.presta, presta.dataset.titolo));
  }
});

$("form-libro").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const libro = {
    titolo: $("l-titolo").value.trim(),
    isbn: $("l-isbn").value.trim(),
    anno: Number($("l-anno").value),
    prezzo: $("l-prezzo").value,
    copie: Number($("l-copie").value),
    autore_id: Number($("l-autore").value),
    categorie: $("l-categorie").value.split(",").map((c) => c.trim()).filter(Boolean),
  };
  const ok = await prova(async () => {
    const creato = await api("POST", "/libri", libro);
    notifica(`Libro "${creato.titolo}" aggiunto (id ${creato.id})`);
  });
  if (ok) {
    bootstrap.Modal.getInstance($("modal-libro")).hide();
    $("form-libro").reset();
    prova(aggiornaTutto);
  }
});

$("form-prestito").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const ok = await prova(async () => {
    const prestito = await api("POST", `/libri/${$("p-libro").value}/prestiti`, { utente: $("p-utente").value.trim() });
    notifica(`Prestito #${prestito.id} registrato per ${prestito.utente}`);
  });
  if (ok) {
    bootstrap.Modal.getInstance($("modal-prestito")).hide();
    prova(() => Promise.all([caricaStatistiche(), caricaPrestiti()]));
  }
});

$("form-autore").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const autore = { nome: $("a-nome").value.trim(), cognome: $("a-cognome").value.trim(), nato_il: $("a-nato").value || null };
  const ok = await prova(async () => {
    const creato = await api("POST", "/autori", autore);
    notifica(`Autore ${creato.nome} ${creato.cognome} aggiunto`);
  });
  if (ok) {
    $("form-autore").reset();
    prova(() => Promise.all([caricaStatistiche(), caricaAutori()]));
  }
});

$("tabella-autori").addEventListener("click", (evento) => {
  const libri = evento.target.closest("[data-libri-autore]");
  const elimina = evento.target.closest("[data-elimina-autore]");
  if (libri) {
    $("form-filtri").reset();
    $("f-autore").value = libri.dataset.libriAutore;
    stato.offset = 0;
    bootstrap.Tab.getOrCreateInstance($("tab-catalogo")).show();
    prova(caricaLibri);
  } else if (elimina) {
    const autore = stato.autori.find((a) => String(a.id) === elimina.dataset.eliminaAutore);
    $("e-autore").value = autore.id;
    $("e-testo").textContent = `Eliminare ${autore.nome} ${autore.cognome}? Verranno cancellati anche i suoi ` +
      `${autore.numero_libri} libri e i relativi prestiti (cascade).`;
    bootstrap.Modal.getOrCreateInstance($("modal-elimina")).show();
  }
});

$("e-conferma").addEventListener("click", async () => {
  const ok = await prova(async () => {
    await api("DELETE", `/autori/${$("e-autore").value}`);
    notifica("Autore eliminato");
  });
  bootstrap.Modal.getInstance($("modal-elimina")).hide();
  if (ok) {
    stato.offset = 0;
    prova(aggiornaTutto);
  }
});

$("tabella-prestiti").addEventListener("click", async (evento) => {
  const pulsante = evento.target.closest("[data-restituisci]");
  if (!pulsante) return;
  const ok = await prova(async () => {
    await api("POST", `/prestiti/${pulsante.dataset.restituisci}/restituzione`);
    notifica(`Prestito #${pulsante.dataset.restituisci} restituito`);
  });
  if (ok) prova(() => Promise.all([caricaStatistiche(), caricaPrestiti()]));
});

$("solo-aperti").addEventListener("change", () => prova(caricaPrestiti));

// all'apertura: prima autori e categorie (servono ai filtri), poi libri e prestiti
prova(async () => {
  await Promise.all([caricaStatistiche(), caricaAutori()]);
  await Promise.all([caricaLibri(), caricaPrestiti()]);
});
