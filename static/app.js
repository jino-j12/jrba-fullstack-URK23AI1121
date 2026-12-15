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
    quote: document.getElementById("quote"),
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

  // ---- price quote ----

  // AI-assisted (Claude Code)
  let quoteRequestId = 0;      // lets us ignore a slow quote that is no longer wanted

  function clearQuote() {
    quoteRequestId += 1;
    el.quote.textContent = "";
  }

  // The server works out the price; the page only shows it (buildQuoteUrl and quoteSummary are in quote.js).
  async function updateQuote() {
    if (selectedHour === null || !el.courtSelect.value || !el.dateInput.value) {
      clearQuote();
      return;
    }
    quoteRequestId += 1;
    const requestId = quoteRequestId;
    el.quote.textContent = "Loading...";
    try {
      const quote = await api(
        buildQuoteUrl(el.courtSelect.value, el.dateInput.value, selectedHour, Number(el.hoursSelect.value))
      );
      if (requestId === quoteRequestId) {
        el.quote.textContent = quoteSummary(quote);
      }
    } catch (err) {
      if (requestId === quoteRequestId) {
        el.quote.textContent = err.message;
      }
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
      clearQuote();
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
    clearQuote();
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
    updateQuote();
  });

  // Reload the slots whenever the court or the date changes.
  for (const eventName of ["change", "input"]) {
    el.courtSelect.addEventListener(eventName, () => loadSlots(false));
    el.dateInput.addEventListener(eventName, () => loadSlots(false));
    el.hoursSelect.addEventListener(eventName, updateQuote);
  }

  // ---- who is logged in ----

  function renderAuth() {
    const loggedIn = currentUser !== null;
    el.userInfo.hidden = !loggedIn;
    el.logoutBtn.hidden = !loggedIn;
    el.authForms.hidden = loggedIn;
    // textContent: a name like <img src=x onerror=alert(1)> is shown as plain text.
    el.userInfo.textContent = loggedIn ? "Logged in as " + currentUser.name : "";
  }

  function sessionEnded() {
    // The server said 401: we are not logged in (any more).
    currentUser = null;
    renderAuth();
    clearMyBookings();
  }

  function showFailure(err) {
    setMessage(err.message, "error");
    if (err.status === 401) {
      sessionEnded();
    }
  }

  async function loadCurrentUser() {
    try {
      const data = await api("/api/auth/me");
      currentUser = data.user;
    } catch (err) {
      currentUser = null;
      if (err.status !== 401) {   // 401 only means "nobody is logged in yet"
        setMessage(err.message, "error");
      }
    }
    renderAuth();
    await loadMyBookings();
  }

  async function signIn(user) {
    currentUser = user;
    el.loginPassword.value = "";
    el.regName.value = "";
    el.regEmail.value = "";
    el.regPassword.value = "";
    renderAuth();
    setMessage("");
    await loadMyBookings();
  }

  // Login and register: fetch with JSON, no page reload.
  function handleAuthSubmit(form, path, readBody) {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const submit = form.querySelector('button[type="submit"]');
      submit.disabled = true;
      setMessage("");
      try {
        const data = await postJson(path, readBody());
        await signIn(data.user);
      } catch (err) {
        setMessage(err.message, "error");
      } finally {
        submit.disabled = false;
      }
    });
  }

  handleAuthSubmit(el.loginForm, "/api/auth/login", () => ({
    email: el.loginEmail.value,
    password: el.loginPassword.value,
  }));

  handleAuthSubmit(el.registerForm, "/api/auth/register", () => ({
    name: el.regName.value,
    email: el.regEmail.value,
    password: el.regPassword.value,
  }));

  el.logoutBtn.addEventListener("click", async () => {
    el.logoutBtn.disabled = true;
    try {
      await postJson("/api/auth/logout", {});
      currentUser = null;
      renderAuth();
      clearMyBookings();
      setMessage("Logged out.", "success");
    } catch (err) {
      setMessage(err.message, "error");
    } finally {
      el.logoutBtn.disabled = false;
    }
  });

  // ---- my bookings ----

  function clearMyBookings() {
    el.myBookings.replaceChildren();
    el.myBookingsNote.textContent = "Log in to see your bookings.";
    el.myBookingsNote.hidden = false;
  }

  function renderMyBookings(bookings) {
    const items = bookings.map((booking) => {
      const item = document.createElement("li");
      item.dataset.id = String(booking.id);

      const text = document.createElement("span");
      text.className = "booking-text";
      // Court, date, time and amount - all set with textContent.
      text.textContent =
        "#" + booking.id + " \u00b7 " + booking.court_name + " \u00b7 " + booking.play_date +
        " \u00b7 " + slotLabel(booking.start_hour) + "\u2013" + slotLabel(booking.start_hour + booking.hours) +
        " \u00b7 " + formatRupees(booking.amount);
      item.appendChild(text);

      const status = document.createElement("span");
      status.className = "status status-" + booking.status;
      status.textContent = booking.status;
      item.appendChild(status);

      if (booking.status === "booked") {
        const cancel = document.createElement("button");
        cancel.type = "button";
        cancel.className = "cancel-btn";
        cancel.textContent = "Cancel";
        cancel.setAttribute("aria-label", "Cancel booking #" + booking.id);
        item.appendChild(cancel);
      }
      return item;
    });

    el.myBookings.replaceChildren(...items);
    el.myBookingsNote.textContent = "You have no bookings yet.";
    el.myBookingsNote.hidden = items.length > 0;
  }

  async function loadMyBookings() {
    if (currentUser === null) {
      clearMyBookings();
      return;
    }
    try {
      const data = await api("/api/bookings/mine");
      renderMyBookings(data.bookings);
    } catch (err) {
      showFailure(err);
    }
  }

  // Cancel button on a booking (one listener for the whole list).
  el.myBookings.addEventListener("click", async (event) => {
    const button = event.target.closest(".cancel-btn");
    if (!button) {
      return;
    }
    const id = button.closest("li").dataset.id;
    button.disabled = true;
    try {
      const booking = await postJson("/api/bookings/" + encodeURIComponent(id) + "/cancel", {});
      setMessage("Cancelled booking #" + booking.id + ".", "success");
    } catch (err) {
      showFailure(err);
    }
    // Refresh both lists so the page matches the server (also after an error).
    await Promise.all([loadSlots(true), loadMyBookings()]);
  });

  // ---- booking ----

  el.bookBtn.addEventListener("click", async () => {
    setMessage("");
    if (!el.courtSelect.value || !el.dateInput.value) {
      setMessage("Choose a court and a date first.", "error");
      return;
    }
    if (selectedHour === null) {
      setMessage("Choose a free start time first.", "error");
      return;
    }

    // The body has no amount: the server works out the price.
    const body = {
      court_id: Number(el.courtSelect.value),
      date: el.dateInput.value,
      start_hour: selectedHour,
      hours: Number(el.hoursSelect.value),
    };

    el.bookBtn.disabled = true;
    try {
      const booking = await postJson("/api/bookings", body);
      setMessage("Booked! Booking #" + booking.id + " \u2014 " + formatRupees(booking.amount), "success");
      await Promise.all([loadSlots(true), loadMyBookings()]);
    } catch (err) {
      showFailure(err);
      if (err.status === 409) {
        await loadSlots(true);   // someone else took it: show what is free now
      }
    } finally {
      el.bookBtn.disabled = false;
    }
  });

  // ---- start ----

  async function init() {
    el.dateInput.value = todayISO();
    const userLoaded = loadCurrentUser();   // runs alongside the courts request
    await loadCourts();
    await loadSlots(true);
    await userLoaded;
  }

  init().catch((err) => setMessage(err.message, "error"));
})();
