(function () {
  "use strict";

  const header = document.getElementById("site-header");
  const navToggle = document.getElementById("nav-toggle");
  const nav = document.getElementById("primary-nav");
  const backdrop = document.getElementById("nav-backdrop");
  const smallScreen = window.matchMedia("(max-width: 980px)");

  function setNav(open) {
    if (!header || !navToggle || !nav || !backdrop) return;
    header.classList.toggle("nav-open", open);
    navToggle.setAttribute("aria-expanded", String(open));
    navToggle.setAttribute("aria-label", open ? "إخفاء قائمة الأقسام" : "إظهار قائمة الأقسام");
    backdrop.hidden = !open;
    document.body.classList.toggle("nav-locked", open && smallScreen.matches);
  }

  if (navToggle) {
    navToggle.addEventListener("click", function () {
      setNav(!header.classList.contains("nav-open"));
    });
  }
  if (backdrop) {
    backdrop.addEventListener("click", function () { setNav(false); });
  }
  if (nav) {
    nav.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () { setNav(false); });
    });
  }
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && header && header.classList.contains("nav-open")) {
      setNav(false);
      if (navToggle) navToggle.focus();
    }
  });
  function syncNav() {
    if (!smallScreen.matches) setNav(false);
  }
  if (smallScreen.addEventListener) smallScreen.addEventListener("change", syncNav);
  else if (smallScreen.addListener) smallScreen.addListener(syncNav);

  /* Reading progress + back to top */
  const progress = document.getElementById("scroll-progress");
  const backToTop = document.getElementById("back-to-top");
  let scrollScheduled = false;

  function onScroll() {
    if (scrollScheduled) return;
    scrollScheduled = true;
    window.requestAnimationFrame(function () {
      scrollScheduled = false;
      const top = window.scrollY || document.documentElement.scrollTop;
      const height = document.documentElement.scrollHeight - window.innerHeight;
      if (progress) progress.style.width = (height > 0 ? Math.min(100, (top / height) * 100) : 0) + "%";
      if (backToTop) backToTop.classList.toggle("is-visible", top > 560);
      if (header) header.classList.toggle("is-scrolled", top > 24);
    });
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  if (backToTop) {
    backToTop.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }

  /* Video filters (the video library page only) */
  const videosSection = document.getElementById("videos");
  const videoGrid = document.getElementById("video-grid");
  const videoCards = videoGrid ? Array.from(videoGrid.querySelectorAll("[data-video-card]")) : [];
  const videoSearch = document.getElementById("video-search");
  const videoSubject = document.getElementById("video-subject");
  const videoStage = document.getElementById("video-stage");
  const videoType = document.getElementById("video-type");
  const videoReset = document.getElementById("video-reset");
  const videoCount = document.getElementById("video-count");
  const videoEmpty = document.getElementById("video-empty");
  const videoMore = document.getElementById("video-more");
  const PAGE_SIZE = 9;
  let videoLimit = PAGE_SIZE;

  function readInitialFilters() {
    if (!videosSection) return {};
    const params = new URLSearchParams(window.location.search);
    return {
      subject: params.get("subject") || videosSection.dataset.initialSubject || "",
      stage: params.get("stage") || videosSection.dataset.initialStage || "",
      type: params.get("type") || videosSection.dataset.initialType || "",
      query: params.get("q") || videosSection.dataset.initialQuery || ""
    };
  }

  function filterState() {
    return {
      subject: videoSubject ? videoSubject.value : "",
      stage: videoStage ? videoStage.value : "",
      type: videoType ? videoType.value : "",
      query: videoSearch ? videoSearch.value.trim().toLowerCase() : ""
    };
  }

  function applyVideoFilters(resetLimit) {
    if (!videoGrid) return;
    if (resetLimit) videoLimit = PAGE_SIZE;
    const state = filterState();
    let visible = 0;
    videoCards.forEach(function (card) {
      const stages = (card.dataset.stages || "").split(/\s+/);
      const matchesSubject = !state.subject || card.dataset.subject === state.subject;
      const matchesStage = !state.stage || stages.indexOf(state.stage) !== -1;
      const matchesType = !state.type || card.dataset.type === state.type;
      const matchesQuery = !state.query || (card.dataset.title || "").toLowerCase().indexOf(state.query) !== -1;
      const matches = matchesSubject && matchesStage && matchesType && matchesQuery;
      if (matches) visible += 1;
      card.classList.toggle("is-hidden", !matches || (matches && visible > videoLimit));
    });
    if (videoCount) videoCount.textContent = visible + " فيديو";
    if (videoEmpty) videoEmpty.hidden = visible !== 0;
    if (videoMore) {
      const remaining = Math.max(0, visible - videoLimit);
      videoMore.hidden = remaining === 0;
      videoMore.textContent = remaining ? "عرض المزيد (" + remaining + ")" : "عرض المزيد";
    }
  }

  const initialFilters = readInitialFilters();
  if (videoSubject && initialFilters.subject) videoSubject.value = initialFilters.subject;
  if (videoStage && initialFilters.stage) videoStage.value = initialFilters.stage;
  if (videoType && initialFilters.type) videoType.value = initialFilters.type;
  if (videoSearch && initialFilters.query) videoSearch.value = initialFilters.query;

  [videoSubject, videoStage, videoType].forEach(function (control) {
    if (control) control.addEventListener("change", function () { applyVideoFilters(true); });
  });
  if (videoSearch) {
    videoSearch.addEventListener("input", function () { applyVideoFilters(true); });
  }
  if (videoReset) {
    videoReset.addEventListener("click", function () {
      if (videoSubject) videoSubject.value = "";
      if (videoStage) videoStage.value = "";
      if (videoType) videoType.value = "";
      if (videoSearch) videoSearch.value = "";
      applyVideoFilters(true);
    });
  }
  if (videoMore) {
    videoMore.addEventListener("click", function () {
      videoLimit += PAGE_SIZE;
      applyVideoFilters(false);
    });
  }
  applyVideoFilters(true);

  /* Open the target disclosure when a cross-page deep link points at it */
  function openTargetDetails(hash) {
    if (!hash || hash.length < 2) return;
    let target;
    try {
      target = document.getElementById(decodeURIComponent(hash.slice(1)));
    } catch (error) {
      return;
    }
    if (!target) return;
    const details = target.matches("details") ? target : target.querySelector("details");
    if (details) details.open = true;
  }

  openTargetDetails(window.location.hash);
  window.addEventListener("hashchange", function () {
    openTargetDetails(window.location.hash);
  });

  /* Video dialog */
  const dialog = document.getElementById("video-dialog");
  const dialogTitle = document.getElementById("video-dialog-title");
  const dialogPlayer = document.getElementById("video-dialog-player");
  const dialogLink = document.getElementById("video-dialog-link");

  function closeVideo() {
    if (!dialog) return;
    if (dialogPlayer) dialogPlayer.replaceChildren();
    if (typeof dialog.close === "function" && dialog.open) dialog.close();
    else dialog.removeAttribute("open");
  }

  function openVideo(button) {
    if (!dialog || !dialogPlayer) return;
    const title = button.dataset.title || "فيديو المراجعة";
    const watch = button.dataset.watch || "#";
    let embed = button.dataset.embed || "";
    if (embed) embed += (embed.indexOf("?") === -1 ? "?" : "&") + "autoplay=1&rel=0";
    if (dialogTitle) dialogTitle.textContent = title;
    if (dialogLink) dialogLink.href = watch;
    const iframe = document.createElement("iframe");
    iframe.src = embed;
    iframe.title = title;
    iframe.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
    iframe.allowFullscreen = true;
    iframe.referrerPolicy = "strict-origin-when-cross-origin";
    dialogPlayer.replaceChildren(iframe);
    if (typeof dialog.showModal === "function") {
      if (!dialog.open) dialog.showModal();
    } else {
      dialog.setAttribute("open", "");
    }
  }

  document.querySelectorAll("[data-video-open]").forEach(function (button) {
    button.addEventListener("click", function () { openVideo(button); });
  });
  document.querySelectorAll("[data-video-close]").forEach(function (button) {
    button.addEventListener("click", closeVideo);
  });
  if (dialog) {
    dialog.addEventListener("close", function () {
      if (dialogPlayer) dialogPlayer.replaceChildren();
    });
    dialog.addEventListener("click", function (event) {
      if (event.target === dialog) closeVideo();
    });
  }

  /* Quiz progress */
  document.querySelectorAll("[data-quiz-form]").forEach(function (form) {
    const total = Number(form.dataset.total || 0);
    const counter = document.getElementById("quiz-answered");
    function updateAnswered() {
      if (!counter) return;
      const checked = new Set();
      form.querySelectorAll("input[type='radio']:checked").forEach(function (input) {
        checked.add(input.name);
      });
      counter.textContent = String(checked.size);
      const status = form.querySelector(".quiz-status");
      if (status) status.dataset.answered = String(checked.size);
      if (checked.size === total) counter.textContent = String(total);
    }
    form.addEventListener("change", updateAnswered);
    updateAnswered();
  });

  /* Reveal sections as they enter the viewport */
  const revealTargets = Array.from(document.querySelectorAll(".reveal"));
  if (revealTargets.length) {
    if ("IntersectionObserver" in window) {
      const revealObserver = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("is-in");
          revealObserver.unobserve(entry.target);
        });
      }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
      revealTargets.forEach(function (target) { revealObserver.observe(target); });
    } else {
      revealTargets.forEach(function (target) { target.classList.add("is-in"); });
    }
  }

  /* Keyboard shortcut: "/" jumps to the video search field */
  if (videoSearch) {
    document.addEventListener("keydown", function (event) {
      if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
      const tag = (event.target.tagName || "").toLowerCase();
      if (event.target.isContentEditable || ["input", "textarea", "select"].indexOf(tag) !== -1) return;
      event.preventDefault();
      if (videosSection) videosSection.scrollIntoView({ behavior: "smooth", block: "start" });
      videoSearch.focus({ preventScroll: true });
      videoSearch.select();
    });
  }

  onScroll();
})();
