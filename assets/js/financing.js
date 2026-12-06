/* Progressive enhancement. No external fetches, tracking or storage. */
(function () {
  "use strict";
  const directory = document.querySelector("[data-fin-directory]");
  if (directory) {
    const query = directory.querySelector("[data-fin-query]");
    const filter = directory.querySelector("[data-fin-filter]");
    const sort = directory.querySelector("[data-fin-sort]");
    const body = directory.querySelector("[data-fin-body]");
    const rows = Array.from(body.querySelectorAll("[data-fin-row]"));
    function update() {
      const needle = query.value.trim().toLowerCase(), mode = filter.value;
      const list = needle.includes(",") ? needle.split(",").map(s => s.trim()).filter(Boolean) : null;
      const ordered = rows.slice().sort((a,b) => sort.value === "ticker"
        ? a.dataset.ticker.localeCompare(b.dataset.ticker)
        : b.dataset.date.localeCompare(a.dataset.date) || a.dataset.ticker.localeCompare(b.dataset.ticker));
      let n = 0;
      ordered.forEach(row => {
        const d = row.dataset;
        let matches = mode === "all" ||
          (mode === "reviewed" && Number(d.reviewed) > 0) ||
          (mode === "map" && Number(d.map) > 0) ||
          (mode === "price" && Number(d.price) > 0) ||
          (mode === "amount" && Number(d.amount) > 0) ||
          (mode === "metadata" && Number(d.primary) + Number(d.excerpt) === 0) ||
          d.topics.split("|").includes(mode);
        matches = matches && (list ? list.includes(d.ticker.toLowerCase()) : (d.ticker + " " + d.company).toLowerCase().includes(needle));
        row.hidden = !matches;
        if (matches) n++;
        body.appendChild(row);
      });
      directory.querySelector("[data-fin-count]").textContent = n + " / " + rows.length + " covered issuers";
      directory.querySelector("[data-fin-empty]").hidden = n !== 0;
    }
    if (typeof location !== "undefined") { const ticker = new URLSearchParams(location.search).get("ticker"); if (ticker) query.value = ticker.slice(0, 100); }
    query.addEventListener("input", update);
    filter.addEventListener("change", update);
    sort.addEventListener("change", update);
    update();
  }
  const profile = document.querySelector("[data-fin-profile]");
  if (profile) {
    const select = profile.querySelector("[data-fin-record-filter]");
    const rows = Array.from(profile.querySelectorAll("[data-fin-record]"));
    function update() {
      let n = 0;
      rows.forEach(row => {
        const d = row.dataset, mode = select.value;
        const match = mode === "all" ||
          (mode === "price" && Number(d.price) > 0) ||
          (mode === "amount" && Number(d.amount) > 0) ||
          (mode === "topic" && Number(d.topic) > 0) ||
          (mode === "metadata" && d.coverage === "metadata") ||
          (mode === "registration" && /Registration|Effectiveness|Withdrawal|Prospectus/.test(d.stage));
        row.hidden = !match;
        if (match) n++;
        if (match && ["price", "amount", "topic"].includes(mode)) row.open = true;
      });
      profile.querySelector("[data-fin-record-count]").textContent = n + " / " + rows.length + " archived records";
      profile.querySelector("[data-fin-record-empty]").hidden = n !== 0;
    }
    select.addEventListener("change", update);
    update();
  }
}());
