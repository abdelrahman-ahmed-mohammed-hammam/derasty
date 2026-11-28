(function () {
  "use strict";

  const shell = document.querySelector(".app-shell");
  const toggle = document.querySelector(".sidebar-toggle");
  const closeButton = document.querySelector(".sidebar-close");
  const sidebar = document.getElementById("app-sidebar");
  const backdrop = document.querySelector(".sidebar-backdrop");
  if (!shell || !toggle || !closeButton || !sidebar || !backdrop) return;

  const smallScreen = window.matchMedia("(max-width: 980px)");

  function isOpen() {
    return shell.classList.contains("nav-open");
  }

  function setOpen(open) {
    shell.classList.toggle("nav-open", open);
    document.body.classList.toggle("nav-locked", open && smallScreen.matches);
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? "إخفاء القائمة" : "إظهار القائمة");

    if (smallScreen.matches) {
      sidebar.setAttribute("aria-hidden", String(!open));
      sidebar.inert = !open;
    } else {
      sidebar.removeAttribute("aria-hidden");
      sidebar.inert = false;
    }
  }

  toggle.addEventListener("click", function () {
    setOpen(!isOpen());
  });

  closeButton.addEventListener("click", function () {
    setOpen(false);
    toggle.focus();
  });

  backdrop.addEventListener("click", function () {
    setOpen(false);
    toggle.focus();
  });

  sidebar.querySelectorAll("a").forEach(function (link) {
    link.addEventListener("click", function () {
      setOpen(false);
    });
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && isOpen()) {
      setOpen(false);
      toggle.focus();
    }
  });

  function sync() {
    if (!smallScreen.matches) setOpen(false);
    else setOpen(isOpen());
  }

  if (smallScreen.addEventListener) smallScreen.addEventListener("change", sync);
  else if (smallScreen.addListener) smallScreen.addListener(sync);
  sync();
})();
