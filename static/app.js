// AI-assisted (Claude Code)
// The booking page. /static/quote.js is loaded first and gives us slotLabel, formatRupees and todayISO.
// Everything is inside a function so our names can never clash with quote.js.
(function () {
  "use strict";

  const el = {
    message: document.getElementById("message"),
    authForms: document.getElementById("auth-forms"),
    loginForm: document.getElementById("login-form"),
    loginEmail: document.getElementById("login-email"),
    loginPassword: document.getElementById("login-password"),
    registerForm: document.getElementById("register-form"),
    regName: document.getElementById("reg-name"),
    regEmail: document.getElementById("reg-email"),
    regPassword: document.getElementById("reg-password"),
    userInfo: document.getElementById("user-info"),
    logoutBtn: document.getElementById("logout-btn"),
    courtSelect: document.getElementById("court-select"),
    dateInput: document.getElementById("date-input"),
    hoursSelect: document.getElementById("hours-select"),
    slots: document.getElementById("slots"),
    bookBtn: document.getElementById("book-btn"),
    myBookings: document.getElementById("my-bookings"),
    myBookingsNote: document.getElementById("my-bookings-note"),
  };

  let currentUser = null;      // the logged-in user, or null
  let selectedHour = null;     // the start hour of the clicked slot, or null
  let slotsRequestId = 0;      // lets us ignore a slow answer that is no longer wanted
  let slotsKey = null;         // "court|date" of the latest slot request

  // ---- messages ----

  function setMessage(text, kind) {
    // textContent only: text from the server or from users is never treated as HTML.
    el.message.textContent = text;
    el.message.className = kind || "";
  }

  // ---- talking to the API (relative URLs only) ----

  class ApiError extends Error {
    constructor(message, status) {
      super(message);
      this.status = status;   // 0 means the server could not be reached
    }
  }

  function errorText(data, response) {
    // The server's own words: its "error" text plus the per-field "details".
    if (data && typeof data.error === "string") {
      let text = data.error;
      if (data.details && typeof data.details === "object") {
        const parts = Object.keys(data.details).map((key) => key + ": " + data.details[key]);
        if (parts.length > 0) {
          text += " (" + parts.join("; ") + ")";
        }
      }
      return text;
    }
    return "Request failed (HTTP " + response.status + (response.statusText ? " " + response.statusText : "") + ").";
  }

  async function api(path, options) {
    let response;
    try {
      response = await fetch(path, Object.assign({ credentials: "same-origin" }, options));
    } catch (networkError) {
      throw new ApiError("Cannot reach the server. Check your connection and try again.", 0);
    }

    // The body may be empty or not JSON (for example an HTML error from a proxy).
    let data = null;
    const text = await response.text();
    if (text) {
      try {
        data = JSON.parse(text);
      } catch (parseError) {
        data = null;
      }
    }

    if (!response.ok) {
      throw new ApiError(errorText(data, response), response.status);
    }
    if (data === null) {
      throw new ApiError("The server sent a reply the page could not read.", response.status);
    }
    return data;
  }

  function postJson(path, body) {
    return api(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  }

  // ---- courts ----

  async function loadCourts() {
    try {
      const data = await api("/api/courts");
      const options = data.courts.map((court) => {
        const option = document.createElement("option");
        option.value = String(court.id);
        option.textContent = court.name;
        return option;
      });
      el.courtSelect.replaceChildren(...options);
      if (options.length === 0) {
        setMessage("No courts are available right now.", "error");
      }
    } catch (err) {
      setMessage(err.message, "error");
    }
  }

  // ---- slots ----

  function renderSlots(slots) {
    const buttons = slots.map((slot) => {
      const button = document.createElement("button");
      button.type = "button";
      button.dataset.hour = String(slot.hour);
      button.textContent = slotLabel(slot.hour);
      button.className = slot.available ? "available" : "booked";
      if (!slot.available) {
        button.disabled = true;
      }
      return button;
    });
    el.slots.replaceChildren(...buttons);
  }

  async function loadSlots(force) {
    const courtId = el.courtSelect.value;
    const date = el.dateInput.value;
    if (!courtId || !date) {
      slotsRequestId += 1;
      slotsKey = null;
      selectedHour = null;
      el.slots.textContent = "Choose a court and a date to see the free hours.";
      return;
    }

    const key = courtId + "|" + date;
    if (!force && key === slotsKey) {
      return;   // the same court and date are already shown or on their way
    }
    slotsKey = key;
    slotsRequestId += 1;
    const requestId = slotsRequestId;
    selectedHour = null;
    el.slots.textContent = "Loading...";

    try {
      const data = await api(
        "/api/courts/" + encodeURIComponent(courtId) + "/slots?date=" + encodeURIComponent(date)
      );
      if (requestId !== slotsRequestId) {
        return;   // the court or date changed while we waited
      }
      renderSlots(data.slots);
    } catch (err) {
      if (requestId !== slotsRequestId) {
        return;
      }
      slotsKey = null;
      el.slots.textContent = "The time slots could not be loaded.";
      setMessage(err.message, "error");
    }
  }

  el.slots.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button || button.disabled || !button.classList.contains("available")) {
      return;
    }
    for (const other of el.slots.querySelectorAll("button")) {
      other.classList.remove("selected");
      other.removeAttribute("aria-pressed");
    }
    button.classList.add("selected");
    button.setAttribute("aria-pressed", "true");
    selectedHour = Number(button.dataset.hour);
  });

  // Reload the slots whenever the court or the date changes.
  for (const eventName of ["change", "input"]) {
    el.courtSelect.addEventListener(eventName, () => loadSlots(false));
    el.dateInput.addEventListener(eventName, () => loadSlots(false));
  }

  // ---- start ----

  async function init() {
    el.dateInput.value = todayISO();
    await loadCourts();
    await loadSlots(true);
  }

  init().catch((err) => setMessage(err.message, "error"));
})();
