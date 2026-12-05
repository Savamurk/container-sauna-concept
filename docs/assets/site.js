"use strict";

const menu = document.querySelector("#site-menu");
const menuTrigger = document.querySelector("#menu-trigger");

if (typeof menu.showModal === "function") {
  const closeMenu = menu.querySelector(".menu-screen__close");
  let destination = "";

  menuTrigger.hidden = false;
  document.querySelector("#menu-fallback").hidden = true;
  menuTrigger.addEventListener("click", () => {
    destination = "";
    menu.showModal();
    menuTrigger.setAttribute("aria-expanded", "true");
    document.documentElement.classList.add("menu-open");
  });

  closeMenu.addEventListener("click", () => menu.close());
  menu.querySelectorAll('a[href^="#"]').forEach(link => {
    link.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      destination = link.hash;
      menu.close();
    });
  });

  menu.addEventListener("close", () => {
    document.documentElement.classList.remove("menu-open");
    menuTrigger.setAttribute("aria-expanded", "false");
    if (!destination) {
      menuTrigger.focus({ preventScroll: true });
      return;
    }

    const section = document.getElementById(destination.slice(1));
    if (!section) return;
    if (location.hash !== destination) history.pushState(null, "", destination);
    section.scrollIntoView();
    const heading = section.querySelector("h2");
    if (heading) {
      heading.tabIndex = -1;
      heading.focus({ preventScroll: true });
    }
  });
}

// Animate a section once as it enters. Content is visible even before observation.
if ("IntersectionObserver" in window && matchMedia("(prefers-reduced-motion: no-preference)").matches) {
  const arrivals = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add("section-arriving");
      arrivals.unobserve(entry.target);
    }
  });
  document.querySelectorAll(".section-intro, .request__intro").forEach(element => arrivals.observe(element));
}

const backToTop = document.querySelector("#back-to-top");

function updateBackToTop() {
  backToTop.hidden = window.scrollY < Math.max(480, window.innerHeight * .9);
}

window.addEventListener("scroll", updateBackToTop, { passive: true });
window.addEventListener("resize", updateBackToTop);
window.addEventListener("pageshow", updateBackToTop);
updateBackToTop();

backToTop.addEventListener("click", event => {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  const title = document.querySelector("#page-title");
  title.tabIndex = -1;
  title.focus({ preventScroll: true });
  if (window.location.hash) window.history.replaceState(null, "", location.pathname + location.search);
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  window.scrollTo({ top: 0, behavior: reducedMotion ? "instant" : "smooth" });
});

const planSwitch = document.querySelector(".plan-switch");
const planButtons = Array.from(planSwitch.querySelectorAll("button"));
const planOptions = planButtons.map(button => document.getElementById(button.getAttribute("aria-controls")));

function showPlan(activeIndex) {
  planButtons.forEach((button, index) => {
    const active = activeIndex === index;
    button.setAttribute("aria-pressed", String(active));
    planOptions[index].hidden = !active;
  });
}

planButtons.forEach((button, index) => {
  button.addEventListener("click", () => showPlan(index));
});

const initialPlan = planOptions.findIndex(option => "#" + option.id === window.location.hash);
showPlan(Math.max(0, initialPlan));
planSwitch.hidden = false;

const dialog = document.querySelector("#preview-dialog");
const previewTitle = document.querySelector("#preview-title");
const previewBody = document.querySelector("#preview-body");
let dialogTrigger;

function openPreview(event, title, content) {
  if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey ||
      typeof dialog.showModal !== "function") return;

  event.preventDefault();
  dialogTrigger = event.currentTarget;
  previewTitle.textContent = title;
  previewBody.replaceChildren(content);
  dialog.showModal();
}

document.querySelectorAll("[data-document]").forEach(link => {
  link.addEventListener("click", event => {
    const key = link.dataset.document;
    const template = document.querySelector("#" + key + "-text");
    const content = document.createElement("div");
    content.className = "legal-copy";
    content.append(template.content.cloneNode(true));
    const title = key === "privacy" ? "Политика конфиденциальности" : "Согласие на обработку данных";
    openPreview(event, title, content);
  });
});

dialog.addEventListener("close", () => {
  previewBody.replaceChildren();
  const trigger = dialogTrigger;
  dialogTrigger = undefined;
  requestAnimationFrame(() => trigger?.focus({ preventScroll: true }));
});

const requestForm = document.querySelector("#request-form");
if (requestForm) enhanceRequestForm(requestForm);

// Keep the country code in the actual value, including before focus and after reset.
function bindRussianPhone(input) {
  const prefix = "+7";
  const digits = text => text.replace(/\D/g, "");
  const national = () => digits(input.value.slice(prefix.length));
  const digitIndex = position => digits(input.value.slice(prefix.length, Math.max(prefix.length, position))).length;

  function render(number, cursor = number.length) {
    const groups = [number.slice(0, 3), number.slice(3, 6), number.slice(6, 8), number.slice(8)];
    let value = prefix;
    if (groups[0]) value += " (" + groups[0];
    if (groups[1]) value += ") " + groups[1];
    if (groups[2]) value += "-" + groups[2];
    if (groups[3]) value += "-" + groups[3];
    input.value = value;
    let pos = prefix.length;
    for (let count = 0; count < cursor && pos < value.length; pos++) {
      if (/\d/.test(value[pos])) count++;
    }
    input.setSelectionRange(pos, pos);
  }

  function edit(start, end, inserted) {
    const old = national();
    const next = old.slice(0, start) + inserted + old.slice(end);
    if (next.length > 10) return;
    render(next, start + inserted.length);
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }

  function readNumber(text) {
    const raw = text.trim();
    if (!/^\+?[\d\s().–-]*$/.test(raw)) return null;
    const num = digits(raw);
    if (raw.startsWith("+")) return raw.startsWith(prefix) ? num.slice(1) : null;
    return /^[78]\d{10}$/.test(num) ? num.slice(1) : num;
  }

  input.addEventListener("beforeinput", event => {
    if (!event.cancelable) return;
    let start = digitIndex(input.selectionStart);
    let end = digitIndex(input.selectionEnd);
    if (event.inputType === "insertText" && event.data !== null) {
      event.preventDefault();
      const number = readNumber(event.data);
      if (number !== null && number.length) edit(start, end, number);
    } else if (event.inputType.startsWith("delete")) {
      event.preventDefault();
      if (start === end && input.selectionStart === input.selectionEnd) {
        if (event.inputType.endsWith("Backward")) start = Math.max(0, start - 1);
        if (event.inputType.endsWith("Forward")) end++;
      }
      edit(start, end, "");
    }
  });

  input.addEventListener("paste", event => {
    if (!event.clipboardData) return;
    event.preventDefault();
    const text = event.clipboardData.getData("text");
    const number = readNumber(text);
    if (number === null || number.length > 10 || !number.length) return;
    if (number.length === 10) edit(0, national().length, number);
    else edit(digitIndex(input.selectionStart), digitIndex(input.selectionEnd), number);
  });

  // Autofill, mobile keyboards and browsers without cancellable beforeinput.
  input.addEventListener("input", () => {
    const number = readNumber(input.value);
    const cursor = input.value.startsWith(prefix) ? digitIndex(input.selectionStart) : number?.length;
    render(number !== null && number.length <= 10 ? number : "", cursor);
  });
  if (input.value !== prefix) input.dispatchEvent(new Event("input"));
}

function enhanceRequestForm(requestForm) {
  requestForm.noValidate = true;
  const email = requestForm.dataset.email;
  const button = requestForm.querySelector('button[type="submit"]');
  if (email) button.disabled = false;
  const requestStatus = document.querySelector("#request-status");
  const nameField = document.querySelector("#request-name");
  const phoneField = document.querySelector("#request-phone");
  const consentField = document.querySelector("#request-consent");

  bindRussianPhone(phoneField);

  const fields = [
    {
      control: nameField,
      message: document.querySelector("#name-error"),
      error: () => nameField.value.trim() ? "" : "Введите имя.",
    },
    {
      control: phoneField,
      message: document.querySelector("#phone-error"),
      error: () => {
        if (phoneField.value === "+7") return "Введите номер телефона.";
        return /^7[3489]\d{9}$/.test(phoneField.value.replace(/\D/g, "")) ? "" : "Введите 10 цифр российского номера после +7.";
      },
    },
    {
      control: consentField,
      message: document.querySelector("#consent-error"),
      error: () => consentField.checked ? "" : "Отметьте согласие, чтобы отправить заявку.",
    },
  ];

  function showFieldError(field, text) {
    field.message.textContent = text;
    field.message.hidden = !text;
    if (text) {
      field.control.setAttribute("aria-invalid", "true");
      field.control.setAttribute("aria-describedby", field.message.id);
    } else {
      field.control.removeAttribute("aria-invalid");
      field.control.removeAttribute("aria-describedby");
    }
  }

  function showStatus(text) {
    requestStatus.textContent = text;
  }

  fields.forEach(field => {
    field.control.addEventListener("input", () => {
      showStatus("");
      if (field.control.hasAttribute("aria-invalid") && !field.error()) showFieldError(field, "");
    });
  });

  [nameField, phoneField].forEach(control => {
    control.addEventListener("blur", () => {
      if (!control.value.trim() || (control === phoneField && control.value === "+7")) return;
      const field = fields.find(item => item.control === control);
      showFieldError(field, field.error());
    });
  });

  requestForm.addEventListener("submit", async event => {
    event.preventDefault();
    const invalid = fields.filter(field => {
      const text = field.error();
      showFieldError(field, text);
      return Boolean(text);
    });

    if (invalid.length) {
      showStatus("");
      invalid[0].control.focus();
      return;
    }

    if (email) {
      const subject = encodeURIComponent("Заявка на баню из морского контейнера");
      const message = [
        "Имя: " + nameField.value.trim().replace(/[\r\n]+/g, " "),
        "Телефон: " + phoneField.value.trim(),
        "",
        "Даю согласие на обработку данных для ответа на эту заявку.",
      ].join("\r\n");
      const mailto = "mailto:" + email + "?subject=" + subject + "&body=" + encodeURIComponent(message);
      window.location.assign(mailto);
      return;
    }

    const submission = requestForm.elements.namedItem("submission");
    button.disabled = true;
    showStatus("Отправляем заявку…");
    try {
      const response = await fetch(requestForm.action, {
        method: "POST",
        headers: { Accept: "application/json" },
        body: new URLSearchParams(new FormData(requestForm)),
      });
      const result = await response.json();
      if (!response.ok) {
        const field = fields.find(item => item.control.name === result.field);
        if (field) {
          showFieldError(field, result.message);
          field.control.focus();
        }
        showStatus(result.message || "Не удалось отправить заявку. Попробуйте ещё раз.");
        return;
      }
      requestForm.reset();
      submission.value = result.submission;
      showStatus("Заявка получена. Свяжемся с вами по указанному номеру.");
    } catch {
      showStatus("Связь прервалась. Попробуйте отправить ещё раз или позвоните по номеру внизу страницы.");
    } finally {
      button.disabled = false;
    }
  });
}
