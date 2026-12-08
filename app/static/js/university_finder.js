/* KR Campus university finder: client-side filters over #finder-data. */
(function () {
    "use strict";
    const root = document.querySelector("[data-finder]");
    const dataEl = document.getElementById("finder-data");
    if (!root || !dataEl) return;

    const items = JSON.parse(dataEl.textContent);
    const ja = window.KRC_TOOL_LANG === "ja";
    const langQ = ja ? "?lang=ja" : "?lang=en";
    const regionLabel = Object.fromEntries((window.KRC_REGIONS || []).map((r) => [r.key, r.label]));
    const form = root.querySelector("form");
    const listEl = root.querySelector("[data-list]");
    const countEl = root.querySelector("[data-count]");
    const moreBtn = root.querySelector("[data-more]");
    const budgetOut = root.querySelector("[data-budget-out]");
    const PAGE = 30;
    const NO_LIMIT = 10000000;
    let shown = PAGE;

    const won = (n) => "₩" + Math.round(n).toLocaleString("en-US");
    const T = ja ? {
        count: (n) => `${n}校`, distance: "通信制", perYear: "/年", perTerm: "1学期", firstYear: "初年度",
        dorm: "寮あり", uni: "大学", school: "語学堂", any: "上限なし",
        none: "条件に合う学校がありません。学費の上限や地域を広げてみてください。",
    } : {
        count: (n) => `${n} match${n === 1 ? "" : "es"}`, distance: "Distance learning", perYear: "/yr", perTerm: "Term", firstYear: "First year",
        dorm: "Dorm info", uni: "University", school: "Language institute", any: "no limit",
        none: "No schools match. Try a higher budget or another region.",
    };

    const params = new URLSearchParams(location.search);
    ["type", "region", "budget", "sort"].forEach((k) => {
        const v = params.get(k);
        if (!v) return;
        const el = form.elements[k];
        if (el instanceof RadioNodeList) {
            const opt = Array.from(el).find((r) => r.value === v);
            if (opt) opt.checked = true;
        } else if (el) {
            el.value = v;
        }
    });
    if (params.get("dorm") === "1") form.elements.dorm.checked = true;

    function state() {
        return {
            type: form.elements.type.value,
            region: form.elements.region.value,
            budget: Number(form.elements.budget.value),
            dorm: form.elements.dorm.checked,
            sort: form.elements.sort.value,
        };
    }

    function filtered(s) {
        const max = s.budget >= NO_LIMIT ? Infinity : s.budget;
        const out = items.filter((i) => (s.type === "all" || i.type === s.type)
            && (!s.region || i.region === s.region)
            && i.yearly <= max
            && (!s.dorm || i.dorm));
        out.sort(s.sort === "name" ? (a, b) => a.name.localeCompare(b.name) : (a, b) => a.yearly - b.yearly);
        return out;
    }

    function card(i) {
        const li = document.createElement("li");
        li.className = "finder-item";
        const a = document.createElement("a");
        a.href = i.link + langQ;
        a.setAttribute("data-track", "finder_result");
        a.setAttribute("data-track-label", i.id);
        const name = document.createElement("strong");
        name.textContent = i.name;
        a.appendChild(name);
        if (i.name_ko) {
            const ko = document.createElement("span");
            ko.className = "finder-ja";
            ko.textContent = i.name_ko;
            a.appendChild(ko);
        }
        const meta = document.createElement("span");
        meta.className = "finder-meta";
        const bits = [i.type === "university" ? T.uni : T.school, regionLabel[i.region] || "—"];
        if (i.distance) bits.push(T.distance);
        if (i.type === "school") bits.push(`${T.perTerm} ${won(i.term)}`);
        if (i.dorm) bits.push(T.dorm);
        meta.textContent = bits.join(" · ");
        a.appendChild(meta);
        const fee = document.createElement("span");
        fee.className = "finder-fee";
        const b = document.createElement("b");
        b.textContent = won(i.yearly) + T.perYear;
        const small = document.createElement("small");
        small.textContent = `${T.firstYear} ${won(i.first_year)}`;
        fee.appendChild(b);
        fee.appendChild(small);
        li.appendChild(a);
        li.appendChild(fee);
        return li;
    }

    let tracked = false;
    function render(fromUser) {
        const s = state();
        budgetOut.textContent = s.budget >= NO_LIMIT ? `(${T.any})` : `(${won(s.budget)})`;
        const res = filtered(s);
        countEl.textContent = T.count(res.length);
        listEl.innerHTML = "";
        if (!res.length) {
            const p = document.createElement("li");
            p.className = "finder-empty";
            p.textContent = T.none;
            listEl.appendChild(p);
        }
        res.slice(0, shown).forEach((i) => listEl.appendChild(card(i)));
        moreBtn.hidden = res.length <= shown;
        if (!fromUser) return;
        const q = new URLSearchParams();
        if (ja) q.set("lang", "ja");
        if (s.type !== "university") q.set("type", s.type);
        if (s.region) q.set("region", s.region);
        if (s.budget < NO_LIMIT) q.set("budget", s.budget);
        if (s.dorm) q.set("dorm", "1");
        if (s.sort !== "cheap") q.set("sort", s.sort);
        history.replaceState(null, "", location.pathname + (q.toString() ? "?" + q : ""));
        if (!tracked && typeof window.gtag === "function") {
            tracked = true;
            window.gtag("event", "university_finder_filter", { event_category: "tool", event_label: s.region || "all", school_type: s.type });
        }
    }

    form.addEventListener("input", () => { shown = PAGE; render(true); });
    form.addEventListener("change", () => { shown = PAGE; render(true); });
    moreBtn.addEventListener("click", () => { shown += PAGE; render(false); });
    render(false);
})();
