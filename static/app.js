"use strict";

const editor = document.querySelector("#row-json");
const submit = document.querySelector("#validate");
const filter = document.querySelector("#filter");
const feedback = document.querySelector("#feedback");
const errors = document.querySelector("#errors");
const list = document.querySelector("#rows");
const count = document.querySelector("#row-count");
const selection = document.querySelector("#selection");

const validExample = {sku: "NB-0805", description: "  Spiral notebook  ", quantity: 8, unit: "pcs"};
const invalidExample = {sku: "nb-805", description: " ", quantity: 0, unit: "box"};
const rows = new Map();
const submittedRows = new Map();

try {
  const priorRows = JSON.parse(sessionStorage.getItem("row-gate:accepted")) ?? [];
  for (const row of priorRows) {
    rows.set(row.sku, row);
    submittedRows.set(row.sku, row);
  }
} catch {
  // The demo still works when browser storage is disabled.
}

function addAcceptedRow(row) {
  rows.set(row.sku, row);
  submittedRows.set(row.sku, row);
  try {
    sessionStorage.setItem("row-gate:accepted", JSON.stringify([...submittedRows.values()]));
  } catch {
    // The row is still available on this page.
  }
}

function restoreView() {
  try {
    return JSON.parse(localStorage.getItem("row-gate:view")) ?? {};
  } catch {
    return {};
  }
}

const saved = restoreView();
const view = {
  filter: typeof saved.filter === "string" ? saved.filter : "",
  selectedSku: typeof saved.selectedSku === "string" ? saved.selectedSku : null,
};

function saveView() {
  try {
    localStorage.setItem("row-gate:view", JSON.stringify(view));
  } catch {
    // Keep the current view usable when browser storage is disabled.
  }
}

function loadExample(example) {
  editor.value = JSON.stringify(example, null, 2);
}

function renderRows() {
  const query = view.filter.trim().toLowerCase();
  const visible = [...rows.values()].filter((row) =>
    [row.sku, row.description, row.unit].some((value) => value.toLowerCase().includes(query))
  );
  count.textContent = `${visible.length} of ${rows.size} accepted rows`;
  list.replaceChildren();
  for (const row of visible) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "row";
    button.setAttribute("aria-pressed", String(row.sku === view.selectedSku));
    button.textContent = `${row.sku} · ${row.description} · ${row.quantity} ${row.unit}`;
    button.addEventListener("click", () => {
      view.selectedSku = row.sku;
      saveView();
      for (const option of list.children) {
        option.setAttribute("aria-pressed", String(option === button));
      }
      showSelection(visible);
    });
    list.append(button);
  }
  showSelection(visible);
}

function showSelection(visible) {
  const row = visible.find((candidate) => candidate.sku === view.selectedSku);
  selection.textContent = row ? JSON.stringify(row, null, 2) : "Select a visible row to inspect its JSON.";
}

async function loadRows() {
  try {
    const response = await fetch("/api/examples");
    if (!response.ok) throw new Error("Example rows could not be loaded.");
    const data = await response.json();
    for (const row of data.rows) {
      if (!rows.has(row.sku)) rows.set(row.sku, row);
    }
    renderRows();
  } catch {
    count.textContent = "Could not load sample rows. You can still submit a request.";
  }
}

document.querySelector("#valid-example").addEventListener("click", () => loadExample(validExample));
document.querySelector("#invalid-example").addEventListener("click", () => loadExample(invalidExample));
filter.value = view.filter;
filter.addEventListener("input", () => {
  view.filter = filter.value;
  saveView();
  renderRows();
});

document.querySelector("#row-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  submit.disabled = true;
  feedback.textContent = "Validating…";
  feedback.dataset.state = "";
  errors.replaceChildren();
  errors.hidden = true;

  try {
    const response = await fetch("/api/rows", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: editor.value,
    });
    const data = await response.json();
    if (response.ok) {
      addAcceptedRow(data.row);
      view.selectedSku = data.row.sku;
      saveView();
      renderRows();
      feedback.textContent = `Accepted ${data.row.sku}. ${response.status} OK.`;
      feedback.dataset.state = "accepted";
    } else {
      feedback.textContent = `Rejected (${response.status}). ${data.error.message}`;
      feedback.dataset.state = "rejected";
      for (const [field, message] of Object.entries(data.error.fields ?? {})) {
        const item = document.createElement("li");
        item.textContent = `${field}: ${message}`;
        errors.append(item);
      }
      errors.hidden = errors.children.length === 0;
    }
  } catch {
    feedback.textContent = "Could not read the API response. Check that the server is running and try again.";
    feedback.dataset.state = "rejected";
  } finally {
    submit.disabled = false;
  }
});

loadExample(validExample);
renderRows();
void loadRows();
