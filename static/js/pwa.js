(function () {
  "use strict";

  const script = document.querySelector("script[data-sw-url]");
  const url = script && script.getAttribute("data-sw-url");
  if (!url || !("serviceWorker" in navigator)) return;

  navigator.serviceWorker.register(url, { scope: "/" }).catch(function () {
    // The site still works normally if the browser declines the service worker.
  });
})();
