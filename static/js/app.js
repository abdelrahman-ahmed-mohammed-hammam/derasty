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
      updateActiveNav(top);
    });
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  if (backToTop) {
    backToTop.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }

  /* Active section in the header navigation */
  const sectionIds = ["subjects", "curriculum", "stages", "videos", "quiz", "sources"];
  const navLinks = {};
  if (nav) {
    nav.querySelectorAll("a[href*='#']").forEach(function (link) {
      const hash = link.getAttribute("href").split("#")[1];
      if (hash) navLinks[hash] = link;
    });
  }
  function updateActiveNav(top) {
    if (!nav) return;
    let current = "";
    sectionIds.forEach(function (id) {
      const section = document.getElementById(id);
      if (section && section.getBoundingClientRect().top <= 150) current = id;
    });
    Object.keys(navLinks).forEach(function (id) {
      navLinks[id].classList.toggle("is-active", id === current);
    });
  }

  /* Subject tabs */
  const tabs = Array.from(document.querySelectorAll("[data-subject-tab]"));
  const panels = Array.from(document.querySelectorAll(".subject-panel"));
  const subjectsSection = document.getElementById("subjects");

  function activateSubject(id, options) {
    const settings = options || {};
    const target = document.getElementById("subject-panel-" + id);
    if (!target) return false;
    tabs.forEach(function (tab) {
      const active = tab.dataset.subjectTab === id;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", String(active));
      tab.tabIndex = active ? 0 : -1;
    });
    panels.forEach(function (panel) {
      panel.hidden = panel !== target;
    });
    if (subjectsSection) subjectsSection.dataset.activeSubject = id;
    if (settings.scroll) {
      window.setTimeout(function () {
        target.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 40);
    }
    if (settings.hash && history.replaceState) {
      history.replaceState(null, "", window.location.pathname + window.location.search + "#subject-panel-" + id);
    }
    return true;
  }

  tabs.forEach(function (tab, index) {
    tab.addEventListener("click", function () {
      activateSubject(tab.dataset.subjectTab, { scroll: true, hash: true });
    });
    tab.addEventListener("keydown", function (event) {
      let nextIndex = null;
      if (event.key === "ArrowLeft") nextIndex = index + 1;
      else if (event.key === "ArrowRight") nextIndex = index - 1;
      else if (event.key === "Home") nextIndex = 0;
      else if (event.key === "End") nextIndex = tabs.length - 1;
      if (nextIndex === null) return;
      event.preventDefault();
      const next = tabs[(nextIndex + tabs.length) % tabs.length];
      next.focus();
      activateSubject(next.dataset.subjectTab, { hash: true });
    });
  });

  document.querySelectorAll("[data-open-subject]").forEach(function (link) {
    link.addEventListener("click", function (event) {
      const id = link.dataset.openSubject;
      if (!id || !document.getElementById("subject-panel-" + id)) return;
      event.preventDefault();
      activateSubject(id, { scroll: false, hash: true });
      const section = document.getElementById("subjects");
      if (section) section.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  function activateFromHash() {
    const hash = window.location.hash;
    const subjectMatch = hash.match(/^#subject-panel-([a-z_]+)$/);
    if (subjectMatch) {
      activateSubject(subjectMatch[1], { scroll: false });
      return;
    }
    const resourceMatch = hash.match(/^#(?:resources|panel-units)-([a-z_]+)$/);
    if (resourceMatch) activateSubject(resourceMatch[1], { scroll: false });
  }
  window.addEventListener("hashchange", activateFromHash);
  activateFromHash();

  /* Video filters */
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
    const initial = {
      subject: params.get("subject") || videosSection.dataset.initialSubject || "",
      stage: params.get("stage") || videosSection.dataset.initialStage || "",
      type: params.get("type") || videosSection.dataset.initialType || "",
      query: params.get("q") || videosSection.dataset.initialQuery || ""
    };
    return initial;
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

  document.querySelectorAll("[data-stage-link]").forEach(function (button) {
    button.addEventListener("click", function () {
      if (videoStage) {
        videoStage.value = button.dataset.stageLink;
        applyVideoFilters(true);
      }
      if (videosSection) videosSection.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  document.querySelectorAll("[data-filter-subject-link]").forEach(function (link) {
    link.addEventListener("click", function () {
      if (videoSubject) {
        videoSubject.value = link.dataset.filterSubjectLink;
        applyVideoFilters(true);
      }
      if (videosSection) videosSection.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  /* Open resource cards when a deep link points at them */
  document.querySelectorAll("a[href^='#resources-'], a[href^='#panel-units-']").forEach(function (link) {
    link.addEventListener("click", function () {
      const id = link.getAttribute("href").slice(1);
      const target = document.getElementById(id);
      if (!target) return;
      const details = target.matches("details") ? target : target.querySelector("details");
      if (details) details.open = true;
    });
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
