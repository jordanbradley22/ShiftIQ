const byId = id => document.getElementById(id);
const money = value => new Intl.NumberFormat("en-US", {style: "currency", currency: "USD"}).format(value);
const number = value => new Intl.NumberFormat("en-US", {maximumFractionDigits: 2}).format(value);
const displayDate = value => new Date(value + (value.length === 7 ? "-01" : "") + "T12:00:00").toLocaleDateString("en-US", {month:"short", ...(value.length === 7 ? {year:"2-digit"} : {day:"numeric"})});
const localToday = () => {
  const d = new Date();
  return [d.getFullYear(), String(d.getMonth()+1).padStart(2,"0"), String(d.getDate()).padStart(2,"0")].join("-");
};
let editing = null;
let currentShifts = [];
let busy = false;
let requestNumber = 0;

async function api(path, method = "GET", data = {}) {
  const options = method === "GET" ? {} : {method, headers: {"Content-Type": "application/json"}, body: JSON.stringify(data)};
  const response = await fetch(path, options);
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Something went wrong.");
  return body;
}

function announce(message, error = false) {
  const status = byId("status");
  status.textContent = message;
  status.hidden = false;
  status.classList.toggle("error", error);
}

function drawChart(points, period) {
  const chart = byId("chart");
  chart.replaceChildren();
  const peak = Math.max(1, ...points.map(point => point.earnings));
  const condensed = points.length > 10;
  if (!points.length) {
    const message = document.createElement("p");
    message.className = "empty muted";
    message.textContent = "Log a shift to see your earnings here.";
    chart.append(message);
  }
  points.forEach(point => {
    const group = document.createElement("div");
    group.className = "bar-group";
    const value = document.createElement("span");
    value.className = "bar-value";
    value.textContent = condensed ? "" : (point.earnings ? "$" + number(point.earnings) : "—");
    const bar = document.createElement("div");
    bar.className = "bar" + (point.earnings ? "" : " zero");
    bar.style.height = Math.max(3, point.earnings / peak * 174) + "px";
    bar.title = displayDate(point.date) + ": " + money(point.earnings);
    bar.setAttribute("role", "img");
    bar.setAttribute("aria-label", bar.title);
    const label = document.createElement("span");
    label.className = "bar-label";
    label.textContent = displayDate(point.date);
    group.append(value, bar, label);
    chart.append(group);
  });
  byId("chart-description").textContent = period === "all" ? "Monthly earnings across all recorded shifts." : "Daily earnings for the selected period.";
  byId("chart-note").textContent = condensed ? "Scroll horizontally if needed; hover over a bar to view its exact amount." : "Each bar shows the total earned on that day.";
}

function drawHistory(shifts) {
  const rows = byId("rows");
  rows.replaceChildren();
  byId("empty").hidden = shifts.length > 0;
  byId("export").disabled = shifts.length === 0;
  shifts.forEach(shift => {
    const row = document.createElement("tr");
    [displayDate(shift.date), shift.job, number(shift.hours), money(shift.earnings), money(shift.rate)].forEach(text => {
      const cell = document.createElement("td");
      cell.textContent = text; // Text, not HTML: user-entered job names stay safe.
      row.append(cell);
    });
    const actions = document.createElement("td");
    const edit = document.createElement("button");
    edit.className = "action"; edit.type = "button"; edit.textContent = "Edit";
    edit.setAttribute("aria-label", "Edit " + shift.job + " shift on " + displayDate(shift.date));
    edit.addEventListener("click", () => editShift(shift));
    const remove = document.createElement("button");
    remove.className = "action delete"; remove.type = "button"; remove.textContent = "Delete";
    remove.setAttribute("aria-label", "Delete " + shift.job + " shift on " + displayDate(shift.date));
    remove.addEventListener("click", async () => {
      if (!window.confirm("Delete this shift?")) return;
      try {
        await api("/api/shifts/" + shift.id, "DELETE");
        if (editing === shift.id) resetForm();
        announce("Shift deleted.");
        await refresh();
      } catch (error) { announce(error.message, true); }
    });
    actions.append(edit, remove); row.append(actions); rows.append(row);
  });
}

async function refresh() {
  const request = ++requestNumber;
  const period = byId("period").value;
  try {
    const data = await api("/api/dashboard?period=" + period);
    if (request !== requestNumber) return;
    currentShifts = data.shifts;
    byId("total").textContent = money(data.total);
    updateGoal(data.week_total);
    byId("hours").textContent = number(data.hours);
    byId("rate").textContent = money(data.rate);
    byId("count").textContent = number(data.count);
    byId("best-job").textContent = data.best_job ? data.best_job.name : "—";
    byId("best-job-detail").textContent = data.best_job ? money(data.best_job.rate) + " per hour" : "Log shifts to compare.";
    byId("best-day").textContent = data.best_day ? displayDate(data.best_day.date) : "—";
    byId("best-day-detail").textContent = data.best_day ? money(data.best_day.earnings) + " earned" : "Your biggest recorded day.";
    byId("week-change").textContent = data.week_change === null ? "—" : (data.week_change > 0 ? "+" : "") + number(data.week_change) + "%";
    byId("week-detail").textContent = data.week_change === null ? "Previous 7-day earnings needed for comparison." : "Compared with the previous 7 days.";
    byId("sample").hidden = !data.database_empty;
    drawChart(data.chart, period);
    drawHistory(data.shifts);
  } catch (error) { if (request === requestNumber) announce(error.message, true); }
}

function resetForm() {
  editing = null;
  byId("shift-form").reset();
  byId("date").value = localToday();
  byId("form-heading").textContent = "Log a shift";
  byId("save").textContent = "Save shift";
  byId("cancel").hidden = true;
}

function editShift(shift) {
  editing = shift.id;
  byId("date").value = shift.date;
  byId("job").value = shift.job;
  byId("hours-input").value = shift.hours;
  byId("earnings").value = shift.earnings;
  byId("form-heading").textContent = "Edit shift";
  byId("save").textContent = "Update shift";
  byId("cancel").hidden = false;
  byId("job").focus();
}

byId("shift-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (busy) return;
  busy = true; byId("save").disabled = true;
  const payload = {date: byId("date").value, job: byId("job").value,
                   hours: byId("hours-input").value, earnings: byId("earnings").value};
  try {
    await api(editing === null ? "/api/shifts" : "/api/shifts/" + editing,
              editing === null ? "POST" : "PUT", payload);
    announce(editing === null ? "Shift saved." : "Shift updated.");
    resetForm();
    await refresh();
  } catch (error) { announce(error.message, true); }
  finally { busy = false; byId("save").disabled = false; }
});

byId("period").addEventListener("change", refresh);
byId("cancel").addEventListener("click", resetForm);
byId("sample").addEventListener("click", async () => {
  if (!window.confirm("Add eight fictional sample shifts to this empty tracker?")) return;
  try { await api("/api/demo", "POST"); announce("Sample shifts loaded. These are fictional examples."); await refresh(); }
  catch (error) { announce(error.message, true); }
});

byId("export").addEventListener("click", () => {
  // Prefix potentially executable spreadsheet formulas in user-entered text.
  const escape = value => {
    let text = String(value);
    if (/^[\s]*[=+\-@]/.test(text)) text = "'" + text;
    return '"' + text.replaceAll('"', '""') + '"';
  };
  const csv = [["Date", "Job", "Hours", "Earnings", "Hourly rate"], ...currentShifts.map(s => [s.date, s.job, s.hours, s.earnings.toFixed(2), s.rate.toFixed(2)])].map(row => row.map(escape).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob([csv], {type:"text/csv;charset=utf-8"}));
  const link = document.createElement("a"); link.href = url; link.download = "shiftiq-earnings.csv"; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

byId("date").max = localToday();
resetForm();
let weeklyEarnings = 0;
const goalInput = byId("weekly-goal");

goalInput.value = localStorage.getItem("weeklyGoal") || 1000;

function updateGoal(earnings = weeklyEarnings) {
    weeklyEarnings = earnings;
    const goal = Number(goalInput.value);

    if (!Number.isFinite(goal) || goal <= 0) {
        return;
    }

    const percent = Math.min(100, earnings / goal * 100);
    const remaining = Math.max(0, goal - earnings);

    byId("goal-earnings").textContent =
        money(earnings) + " of " + money(goal);

    byId("goal-progress").value = percent;

    byId("goal-message").textContent =
        remaining === 0 ? "Goal achieved!" :
        money(remaining) + " remaining";

    localStorage.setItem("weeklyGoal", goal);
}

goalInput.addEventListener("input", () => updateGoal());
refresh();
