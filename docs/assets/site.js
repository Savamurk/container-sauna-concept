"use strict";

const navLinks = document.querySelectorAll(".nav a");
const roomLinks = document.querySelectorAll("[data-room-link]");
const roomRegions = document.querySelectorAll("[data-room-region]");
const roomDetails = document.querySelectorAll("[data-room-detail]");
const planSelection = document.querySelector("#plan-selection");

function reflectRoom() {
  const hash = window.location.hash;
  const room = hash.slice(1);
  const section = ["shower", "rest"].includes(room) ? "#plan" : hash;
  navLinks.forEach(link => {
    if (link.hash === section) {
      link.setAttribute("aria-current", "location");
    } else {
      link.removeAttribute("aria-current");
    }
  });
  roomLinks.forEach(link => {
    if (link.dataset.roomLink === room) {
      link.setAttribute("aria-current", "location");
    } else {
      link.removeAttribute("aria-current");
    }
  });
  roomRegions.forEach(region => {
    region.hidden = region.dataset.roomRegion !== room;
  });
  let summary = "";
  roomDetails.forEach(detail => {
    const active = detail.dataset.roomDetail === room;
    detail.classList.toggle("is-selected", active);
    if (active) {
      const name = detail.querySelector("dt").textContent.trim();
      const size = detail.querySelector(".spaces__size").textContent;
      summary = name + " ? " + size;
    }
  });
  planSelection.textContent = summary;
}

window.addEventListener("hashchange", reflectRoom);
reflectRoom();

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

document.querySelector("[data-open-plan]").addEventListener("click", event => {
  const image = document.querySelector(".drawing__image img").cloneNode();
  image.removeAttribute("loading");
  openPreview(event, "Планировка", image);
});

document.querySelectorAll("[data-open-image]").forEach(link => {
  link.addEventListener("click", event => {
    const image = document.createElement("img");
    image.src = link.href;
    image.alt = link.dataset.imageTitle;
    openPreview(event, image.alt, image);
  });
});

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

    const button = requestForm.querySelector('button[type="submit"]');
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
