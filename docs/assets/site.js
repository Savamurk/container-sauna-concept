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

function enhanceRequestForm(requestForm) {
  requestForm.noValidate = true;
  const email = requestForm.dataset.email;
  const button = requestForm.querySelector('button[type="submit"]');
  if (email) button.disabled = false;
  const requestStatus = document.querySelector("#request-status");
  const nameField = document.querySelector("#request-name");
  const phoneField = document.querySelector("#request-phone");
  const consentField = document.querySelector("#request-consent");

  function validPhone(value) {
    const phone = value.trim();
    if (!/^\+?[\d ().\-\u2010-\u2013]+$/.test(phone)) return false;
    const digits = phone.replace(/\D/g, "");
    if (/^[78]\d{10}$/.test(digits) || /^[3489]\d{9}$/.test(digits)) return true;
    return /^\+[1-9]/.test(phone) && /^\d{8,15}$/.test(digits) && digits[0] !== "7";
  }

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
        if (!phoneField.value.trim()) return "Введите номер телефона.";
        return validPhone(phoneField.value) ? "" : "Проверьте номер. Например, +7 900 000-00-00.";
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
      if (!control.value.trim()) return;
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
      showStatus(invalid.length === 1 ? "Проверьте выделенное поле." : "Проверьте выделенные поля.");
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
      showStatus("Отправьте письмо в почтовом приложении.");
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
