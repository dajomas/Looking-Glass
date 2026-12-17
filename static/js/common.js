// Shared helpers for every page.
(function () {
  "use strict";
  // Confirm destructive form posts: <form data-confirm="Really?">
  document.addEventListener("submit", (ev) => {
    const msg = ev.target.getAttribute && ev.target.getAttribute("data-confirm");
    if (msg && !window.confirm(msg)) ev.preventDefault();
  });
  // Links to the viewer portal on the same host but the viewer port.
  document.querySelectorAll("[data-viewer-link]").forEach((a) => {
    const port = a.getAttribute("data-port");
    const path = a.getAttribute("data-path") || "/";
    a.href = `${location.protocol}//${location.hostname}:${port}${path}`;
  });
  // Flash messages come from ?ok= / ?err=: drop them from the address so a reload does not show them again.
  const params = new URLSearchParams(location.search);
  if (params.has("ok") || params.has("err")) {
    params.delete("ok"); params.delete("err");
    const query = params.toString();
    history.replaceState(history.state, "", location.pathname + (query ? "?" + query : "") + location.hash);
  }
  // Success messages fade out and then make room; errors stay until dismissed.
  document.querySelectorAll(".flash-ok").forEach((el) => setTimeout(() => {
    el.classList.add("fade");
    setTimeout(() => el.remove(), 700);
  }, 4000));
  document.querySelectorAll(".flash-err").forEach((el) => {
    const close = document.createElement("button");
    close.type = "button"; close.className = "flash-close"; close.textContent = "×";
    close.setAttribute("aria-label", "Dismiss message");
    close.addEventListener("click", () => el.remove());
    el.append(close);
  });
})();
