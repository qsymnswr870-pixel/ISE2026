"use strict";

const element = id => document.getElementById(id);
const loginForm = element("login-form");
const qrForm = element("qr-form");
const editor = element("editor");
const editorForm = element("editor-form");
const tabs = [...document.querySelectorAll("[data-tab]")];
const locationSelect = element("location");
const filter = element("filter");
let role = null;
let currentTab = "stations";
let stateRequest = 0;
let editing = null;

function node(tag, text = "", className = "") {
  const result = document.createElement(tag);
  result.textContent = text;
  result.className = className;
  return result;
}

function button(label, callback) {
  const result = node("button", label);
  result.type = "button";
  result.addEventListener("click", callback);
  return result;
}

function message(id, text = "", error = false) {
  const target = element(id);
  target.textContent = text;
  target.classList.toggle("error", error);
}

async function api(path, data) {
  const options = data
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) }
    : {};
  const response = await fetch(path, options);
  const result = await response.json();
  if (!response.ok) {
    if (response.status === 401 && role) showSignIn();
    throw new Error(result.message);
  }
  return result;
}

function action(name, fields = {}) {
  return api("/api/action", { action: name, ...fields });
}

async function busy(form, callback) {
  const submitters = [...form.querySelectorAll('[type="submit"]')];
  for (const control of submitters) control.disabled = true;
  try {
    await callback();
  } finally {
    for (const control of submitters) control.disabled = false;
  }
}

function showSignIn() {
  ++stateRequest;
  role = null;
  if (editor.open) editor.close();
  element("workspace").hidden = true;
  element("account").hidden = true;
  element("sign-in").hidden = false;
  loginForm.reset();
  qrForm.reset();
  filter.value = "";
  locationSelect.selectedIndex = 0;
  message("rental-feedback");
  loginForm.elements.email.focus();
}

function setRole(value) {
  role = value;
  currentTab = role === "Admin" ? "inventory" : "stations";
  element("sign-in").hidden = true;
  element("account").hidden = false;
  element("account-role").textContent = role;
  element("workspace").hidden = false;
  element("filter-wrap").hidden = role !== "Admin";
  element("records-title").textContent = role === "Admin" ? "Rental records" : "My rentals";
  document.querySelector('[data-tab="records"]').textContent = element("records-title").textContent;
  for (const tab of tabs) {
    tab.hidden = (role === "Admin" && tab.dataset.tab === "stations")
      || (role === "User" && tab.dataset.tab === "inventory");
  }
  selectTab(currentTab);
}

function selectTab(name) {
  currentTab = name;
  for (const tab of tabs) {
    const selected = tab.dataset.tab === name;
    if (selected) tab.setAttribute("aria-current", "page");
    else tab.removeAttribute("aria-current");
    element(tab.dataset.tab).hidden = !selected;
  }
}

function formatTime(time) {
  return new Date(time * 1000).toISOString().replace("T", " ").slice(0, 19) + " UTC";
}

function row(title, details, control) {
  const body = node("div");
  const summary = node("div", "", "detail");
  for (const detail of details) summary.append(node("span", detail));
  body.append(node("strong", title), summary);
  const result = node("div", "", "row");
  result.append(body);
  if (control) result.append(control);
  return result;
}

function stationDetails(station) {
  return [station.qr_code, station.available_banks + " available", station.free_slots + " free slots"];
}

function renderUser(data) {
  element("station-list").replaceChildren(...data.stations.map(station => row(
    station.name,
    [station.distance.toFixed(2) + " km", ...stationDetails(station)],
    button("Use QR", () => {
      qrForm.elements.code.value = station.qr_code;
      qrForm.elements.code.focus();
    }),
  )));
  const rental = element("active-rental");
  const { active, pricing } = data;
  rental.replaceChildren(node("p", "No open rental."));
  if (active) {
    rental.replaceChildren(
      node("span", active.status, "status"),
      node("p", "Power bank: " + active.power_bank_id),
      node("p", "Deposit: " + pricing.deposit + " CNY"),
      node("p", "Current fee: " + active.fee_cny + " CNY"),
    );
  }
  element("failure-option").hidden = !data.test_mode;
  element("pricing").textContent = "First " + pricing.free_minutes + " minutes free. Then "
    + pricing.hourly_rate + " CNY per started hour, up to " + pricing.daily_cap
    + " CNY per 24 hours. Simulated deposit: " + pricing.deposit + " CNY.";
}

function renderAdmin(data) {
  element("inventory-list").replaceChildren(...data.stations.map(station => row(
    station.name,
    [...stationDetails(station), "Capacity: " + (station.available_banks + station.free_slots)],
    button("Edit", () => editStation(station)),
  )));
  element("bank-list").replaceChildren(...data.banks.map(bank => row(
    bank.id, [bank.status, bank.station_name ?? "No station"],
    bank.status === "Available" ? button("Move", () => editBank(bank)) : null,
  )));
  element("clock").hidden = !data.test_mode;
  element("clock-time").textContent = formatTime(data.now);
}

function renderRecords(records) {
  const rows = records.map(record => {
    const details = ["Started: " + formatTime(record.started_at), "Fee: " + record.fee_cny + " CNY"];
    if (record.closed_at !== null) details.push("Closed: " + formatTime(record.closed_at));
    if (record.refund_cny !== null) details.push("Refund: " + record.refund_cny + " CNY");
    if (role === "Admin") details.unshift("User: " + record.username);
    return row("#" + record.id + " · " + record.power_bank_id, details, node("span", record.status, "status"));
  });
  element("record-list").replaceChildren(...(rows.length ? rows : [node("p", "No matching rentals.")]));
}

async function refresh() {
  const requested = ++stateRequest;
  const wasSignedIn = role !== null;
  const query = new URLSearchParams({ location: locationSelect.value, overdue: filter.value });
  try {
    const data = await api("/api/state?" + query);
    if (requested !== stateRequest) return;
    if (role !== data.role) setRole(data.role);
    if (data.role === "User") renderUser(data);
    else renderAdmin(data);
    renderRecords(data.records);
    message("workspace-status");
  } catch (error) {
    if (requested !== stateRequest) return;
    if (wasSignedIn) message("workspace-status", error.message, true);
    else if (error.message !== "Sign in to continue.") message("login-error", error.message, true);
  }
}

function openEditor(title, actionName, values, fields) {
  editing = { actionName, values };
  element("editor-title").textContent = title;
  message("editor-error");
  const inputs = fields.map(([name, label, value, type]) => {
    const caption = node("label", label);
    const input = node("input");
    input.name = name;
    input.type = type;
    input.value = value;
    input.required = true;
    if (type === "number") input.step = name === "capacity" ? "1" : "any";
    if (name === "capacity") input.min = "0";
    caption.append(input);
    return caption;
  });
  element("editor-fields").replaceChildren(...inputs);
  editor.showModal();
}

function editStation(station) {
  openEditor(station ? "Edit station" : "Add station", "save-station", { id: station?.id }, [
    ["name", "Station name", station?.name ?? "", "text"],
    ["code", "Station QR code", station?.qr_code ?? "", "text"],
    ["capacity", "Capacity", station ? station.available_banks + station.free_slots : 1, "number"],
    ["x", "X coordinate (km)", station?.x_km ?? 0, "number"],
    ["y", "Y coordinate (km)", station?.y_km ?? 0, "number"],
  ]);
}

function editBank(bank) {
  const fields = [["code", "Destination station QR code", bank?.station_code ?? "", "text"]];
  if (!bank) fields.unshift(["id", "Power bank ID", "", "text"]);
  openEditor(bank ? "Move " + bank.id : "Add power bank", "save-bank", { id: bank?.id, add: !bank }, fields);
}

loginForm.addEventListener("submit", event => {
  event.preventDefault();
  busy(loginForm, async () => {
    message("login-error");
    try {
      const fields = Object.fromEntries(new FormData(loginForm));
      const signedIn = await action("sign-in", fields);
      loginForm.reset();
      setRole(signedIn.role);
      await refresh();
      document.querySelector('[aria-current="page"]').focus();
    } catch (error) {
      message("login-error", error.message, true);
      loginForm.elements.password.value = "";
      loginForm.elements.password.focus();
    }
  });
});

element("sign-out").addEventListener("click", async () => {
  try {
    await action("sign-out");
    showSignIn();
  } catch (error) {
    message("workspace-status", error.message, true);
  }
});
for (const tab of tabs) tab.addEventListener("click", () => {
  selectTab(tab.dataset.tab);
  refresh();
});
locationSelect.addEventListener("change", refresh);
filter.addEventListener("change", refresh);

qrForm.addEventListener("submit", event => {
  event.preventDefault();
  const operation = event.submitter?.value ?? "check-qr";
  busy(qrForm, async () => {
    try {
      const fields = {
        code: qrForm.elements.code.value, location: locationSelect.value,
        simulate_failure: qrForm.elements.simulate_failure.checked,
      };
      message("rental-feedback", (await action(operation, fields)).message);
    } catch (error) {
      message("rental-feedback", error.message, true);
    }
    await refresh();
  });
});

element("advance").addEventListener("change", async event => {
  const seconds = event.target.value;
  event.target.value = "";
  if (!seconds) return;
  try {
    await action("advance-clock", { seconds });
    await refresh();
  } catch (error) {
    message("workspace-status", error.message, true);
  }
});
element("add-station").addEventListener("click", () => editStation());
element("add-bank").addEventListener("click", () => editBank());
element("cancel-editor").addEventListener("click", () => editor.close());
editorForm.addEventListener("submit", event => {
  event.preventDefault();
  busy(editorForm, async () => {
    try {
      await action(editing.actionName, { ...editing.values, ...Object.fromEntries(new FormData(editorForm)) });
      editor.close();
      await refresh();
    } catch (error) {
      message("editor-error", error.message, true);
    }
  });
});
refresh();
