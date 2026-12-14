// JavaScript dell'interfaccia di AlNaoAIRunners (nessuna libreria oltre Bootstrap).
"use strict";

// Le date nel database sono UTC: qui vengono mostrate nell'ora locale del browser.
function showLocalTimes(root = document) {
  root.querySelectorAll("time[data-utc]").forEach((el) => {
    if (!el.dataset.utc) return;
    const date = new Date(el.dataset.utc + "Z");
    el.textContent = date.toLocaleString("it-IT", { dateStyle: "short", timeStyle: "short" });
    el.title = el.dataset.utc + " UTC";
  });
}

// Conferma per i pulsanti distruttivi (form con data-confirm).
function enableConfirmations() {
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });
}

// ---------- form del piano ----------

function toLocalInputValue(date) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

// Rinumera i task nell'ordine in cui compaiono: nomi (prompt_3 -> prompt_2), id e label.
function renumberTasks(container) {
  container.querySelectorAll("[data-task-row]").forEach((row, index) => {
    const n = index + 1;
    row.querySelector("[data-step]").textContent = n;
    row.querySelectorAll("[name], [id], label[for]").forEach((el) => {
      for (const attr of ["name", "id", "for"]) {
        const value = el.getAttribute(attr);
        if (value) el.setAttribute(attr, value.replace(/_(\d+|__I__)$/, `_${n}`));
      }
    });
  });
}

function initPlanForm() {
  const form = document.getElementById("plan-form");
  const tasks = document.getElementById("tasks");
  const template = document.getElementById("task-template");
  const addButton = document.getElementById("add-task");
  const schedule = document.getElementById("schedule_time");

  // orario: UTC salvato -> ora locale nel campo; nuovo piano -> adesso
  schedule.value = toLocalInputValue(schedule.dataset.utc ? new Date(schedule.dataset.utc + "Z") : new Date());

  addButton.addEventListener("click", () => {
    if (tasks.querySelectorAll("[data-task-row]").length >= Number(addButton.dataset.max)) {
      window.alert(`Massimo ${addButton.dataset.max} task per piano`);
      return;
    }
    tasks.append(template.content.cloneNode(true));
    renumberTasks(tasks);
  });

  tasks.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    const row = button.closest("[data-task-row]");
    if (button.hasAttribute("data-remove")) {
      row.remove();
    } else if (button.dataset.move === "-1" && row.previousElementSibling) {
      row.previousElementSibling.before(row);
    } else if (button.dataset.move === "1" && row.nextElementSibling) {
      row.nextElementSibling.after(row);
    }
    renumberTasks(tasks);
  });

  form.addEventListener("submit", () => {
    renumberTasks(tasks);
    document.getElementById("tz_offset").value = new Date(schedule.value).getTimezoneOffset();
  });
}

// ---------- pagina del piano ----------

// Ogni 5 secondi: se cambia lo stato del piano o di un task si ricarica la pagina,
// altrimenti si aggiorna solo il log (mantenendo lo scorrimento in fondo).
function initPlanPage() {
  const plan = document.getElementById("plan");
  const log = document.getElementById("plan-log");
  const info = document.getElementById("refresh-info");
  const signature = (data) =>
    [data.status, data.stop_requested, ...data.tasks.map((t) => `${t.id}:${t.status}:${t.attempts}:${t.cancel_requested}`)].join("|");
  let current = null;
  log.scrollTop = log.scrollHeight;

  async function refresh() {
    try {
      const response = await fetch(plan.dataset.api, { headers: { Accept: "application/json" } });
      if (!response.ok) return;
      const data = await response.json();
      const next = signature(data);
      if (current !== null && next !== current) {
        window.location.reload();
        return;
      }
      current = next;
      const atBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 30;
      if (data.log && log.textContent !== data.log) {
        log.textContent = data.log;
        if (atBottom) log.scrollTop = log.scrollHeight;
      }
      info.textContent = `aggiornato alle ${new Date().toLocaleTimeString("it-IT")}`;
    } catch (error) {
      info.textContent = "aggiornamento non riuscito";
    }
  }

  refresh();
  setInterval(refresh, 5000);
}

document.addEventListener("DOMContentLoaded", () => {
  showLocalTimes();
  enableConfirmations();
});
