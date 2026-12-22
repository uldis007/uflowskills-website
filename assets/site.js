(() => {
  const languageMenu = document.querySelector(".languages");
  const languageLinks = Array.from(languageMenu.querySelectorAll("a[data-language]"));
  const language = document.documentElement.lang;
  // Home pages keep their existing form HTML unchanged. Add the same localized
  // Learning entry that is already rendered in every book and learning page.
  const navigation = document.querySelector("header nav");
  const learningLabel = {en:"Learning",lv:"Mācības",de:"Lernen",fr:"Apprendre",es:"Aprender"};
  if (navigation && !navigation.querySelector("[data-learning-nav]")) {
    const link = document.createElement("a");
    const prefix = language === "en" ? "" : "/" + language;
    link.href = prefix + "/learning/";
    link.textContent = learningLabel[language] || learningLabel.en;
    link.dataset.learningNav = "";
    const books = navigation.querySelector('a[href$="#topics"]');
    const tapo = navigation.querySelector('a[href$="/tapo/"]');
    if (books && tapo) {
      tapo.before(books);
      tapo.after(link);
    } else {
      navigation.append(link);
    }
  }
  const preferenceKey = "uflow-lang";
  const forced = new URLSearchParams(location.search).get("lang");
  function saveLanguage(code) {
    try { localStorage.setItem(preferenceKey, code); } catch { /* Storage is optional. */ }
  }
  let preferred;
  try { preferred = localStorage.getItem(preferenceKey); } catch { /* Private browsing. */ }
  const queryLink = languageLinks.find(link => link.dataset.language === forced);
  if (queryLink) saveLanguage(forced);
  const detected = Array.from(navigator.languages || [navigator.language])
    .map(code => code.split("-")[0].toLowerCase())
    .find(code => languageLinks.some(link => link.dataset.language === code));
  const target = queryLink || (language === "en" && languageLinks.find(link =>
    link.dataset.language === (preferred || detected)));
  if (target && target.dataset.language !== language) {
    const next = new URL(target.href);
    next.hash = location.hash;
    location.replace(next.href);
    return;
  }
  languageLinks.forEach(link => {
    link.addEventListener("click", () => {
      saveLanguage(link.dataset.language);
      link.hash = location.hash;
    });
  });
  document.addEventListener("click", event => {
    if (!languageMenu.contains(event.target)) languageMenu.open = false;
  });
  languageMenu.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      languageMenu.open = false;
      languageMenu.querySelector("summary").focus();
    }
  });

  const dialog = document.querySelector("#reader");
  if (dialog && typeof dialog.showModal === "function") {
    const pages = Array.from(document.querySelectorAll("[data-preview]"));
    const image = dialog.querySelector("[data-reader-image]");
    const scroller = dialog.querySelector(".reader-scroll");
    const previous = dialog.querySelector("[data-prev]");
    const next = dialog.querySelector("[data-next]");
    let current = 0;
    function showPage(index) {
      current = index;
      const link = pages[index];
      image.src = link.href;
      image.alt = link.querySelector("img").alt;
      image.classList.remove("zoom");
      scroller.scrollTo(0,0);
      dialog.querySelector("[data-reader-page]").textContent =
        link.parentElement.querySelector(".page-label").textContent;
      previous.disabled = current === 0;
      next.disabled = current === pages.length - 1;
    }
    pages.forEach((link, index) => link.addEventListener("click", event => {
      event.preventDefault();
      showPage(index);
      dialog.showModal();
      dialog.querySelector("[data-close]").focus();
    }));
    previous.addEventListener("click", () => showPage(current - 1));
    next.addEventListener("click", () => showPage(current + 1));
    image.addEventListener("click", () => image.classList.toggle("zoom"));
    dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", event => { if (event.target === dialog) dialog.close(); });
    dialog.addEventListener("keydown", event => {
      if (event.key === "ArrowLeft" && current > 0) showPage(current - 1);
      if (event.key === "ArrowRight" && current < pages.length - 1) showPage(current + 1);
    });
  }

  const form = document.querySelector("#contact-form");
  if (!form) return;
  const status = form.querySelector("[role=status]");
  const submit = form.querySelector("button");
  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (submit.disabled || form.elements.botcheck.checked || !form.reportValidity()) return;
    const data = Object.fromEntries(new FormData(form));
    data.subject = "UFlow Skills · " + data.tema + " (" + data.name + ")";
    submit.disabled = true;
    status.textContent = form.dataset.sending;
    try {
      const response = await fetch(form.action, {
        method:"POST", headers:{"Content-Type":"application/json","Accept":"application/json"},
        body:JSON.stringify(data)
      });
      if (!response.ok || !(await response.json()).success) throw new Error("Send failed");
      form.reset();
      status.textContent = form.dataset.success;
    } catch {
      status.textContent = form.dataset.error;
    } finally {
      submit.disabled = false;
    }
  });
})();
