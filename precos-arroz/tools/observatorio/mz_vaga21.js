/* Vaga 21 (reunião presencial de 23/11/2026). Inserido no bundle por patch_vaga21.py.
   Usa apenas T (jsx), l (React), N (números) e B (linha de fonte), que existem no nível de topo do bundle. */

/* ---------- utilitários ---------- */
function MzX(tag, props, children) {
  return (0, T.jsx)(tag, children === void 0 ? props || {} : { ...(props || {}), children });
}
function MzDay(iso) {
  let m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso ?? ``));
  return m ? `${m[3]}/${m[2]}/${m[1]}` : String(iso ?? `—`);
}
function MzToday() {
  let d = new Date();
  return new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
}
function MzDaysSince(iso) {
  let t = Date.parse(String(iso).slice(0, 10) + `T00:00:00Z`);
  return isFinite(t) ? Math.round((MzToday() - t) / 864e5) : null;
}
function MzMonthEnd(y, m) {
  return new Date(Date.UTC(y, m, 0)).toISOString().slice(0, 10);
}
function MzStore(key, def) {
  try {
    let v = JSON.parse(window.localStorage.getItem(key) ?? `null`);
    return v ?? def;
  } catch {
    return def;
  }
}
function MzKeep(key, v) {
  try {
    window.localStorage.setItem(key, JSON.stringify(v));
    return !0;
  } catch {
    return !1;
  }
}

/* ---------- índice de gráficos no início de cada painel ---------- */
function MzTocScan() {
  let main = document.querySelector(`.dashboard-main`);
  if (!main) return [];
  return Array.from(main.querySelectorAll(`section.visual-card[id]`))
    .filter((s) => s.offsetParent !== null)
    .map((s) => {
      let h = s.querySelector(`h2`);
      let n = s.querySelector(`.chart-number`);
      let src = Array.from(new Set(Array.from(s.querySelectorAll(`.chart-source a`)).map((a) => a.textContent.trim().split(` — `)[0].split(` - `)[0]))).filter((t) => t && !/^\d+$/.test(t));
      return { id: s.id, num: n ? n.textContent.trim() : ``, title: h ? h.textContent.trim() : s.id, src };
    });
}
function MzToc({ page, go }) {
  let [items, setItems] = (0, l.useState)([]);
  (0, l.useEffect)(() => {
    let last = ``, timer = 0;
    let run = () => {
      let it = MzTocScan(), k = JSON.stringify(it);
      if (k !== last) { last = k; setItems(it); }
    };
    let main = document.querySelector(`.dashboard-main`);
    let obs = new MutationObserver(() => { clearTimeout(timer); timer = setTimeout(run, 120); });
    main && obs.observe(main, { childList: !0, subtree: !0, characterData: !0 });
    run();
    return () => { obs.disconnect(); clearTimeout(timer); };
  }, [page]);
  if (!items.length) return null;
  let showSrc = page === `prices`;
  return (0, T.jsxs)(`nav`, {
    className: `mz-toc`,
    "aria-label": `Gráficos deste painel`,
    children: [
      (0, T.jsxs)(`div`, {
        className: `mz-toc-head`,
        children: [
          MzX(`b`, {}, showSrc ? `Neste painel (um quadro por fonte)` : `Neste painel`),
          MzX(`small`, {}, `${items.length} ${items.length === 1 ? `gráfico` : `gráficos`}. Carregue num título para ir direto ao gráfico.`)
        ]
      }),
      MzX(`ol`, {}, items.map((it) =>
        (0, T.jsx)(`li`, {
          children: (0, T.jsxs)(`a`, {
            href: `#${it.id}`,
            onClick: (ev) => { ev.preventDefault(); document.getElementById(it.id)?.scrollIntoView({ behavior: `smooth`, block: `start` }); },
            children: [
              MzX(`span`, { className: `mz-toc-num` }, it.num || `•`),
              (0, T.jsxs)(`span`, {
                className: `mz-toc-title`,
                children: [it.title, showSrc && it.src.length ? MzX(`em`, {}, it.src.join(`, `)) : null]
              })
            ]
          })
        }, it.id)
      )),
      MzX(`button`, { type: `button`, className: `mz-toc-monitor`, onClick: () => (go || MzGo.f)(`monitor`) }, `Periodicidade e estado de atualização das fontes →`)
    ]
  });
}

/* ---------- seleção múltipla (variedades) ---------- */
function MzMultiPick({ label, options, value, onChange }) {
  let [open, setOpen] = (0, l.useState)(!1), [q, setQ] = (0, l.useState)(``), ref = (0, l.useRef)(null);
  (0, l.useEffect)(() => {
    if (!open) return;
    let f = (e) => { ref.current && !ref.current.contains(e.target) && setOpen(!1); };
    document.addEventListener(`mousedown`, f);
    return () => document.removeEventListener(`mousedown`, f);
  }, [open]);
  let sel = value ?? [], shown = options.filter((o) => o.toLowerCase().includes(q.trim().toLowerCase()));
  let txt = sel.length === 0 ? `Todas` : sel.length === 1 ? sel[0] : `${sel.length} variedades`;
  let flip = (o) => onChange(sel.includes(o) ? sel.filter((x) => x !== o) : [...sel, o]);
  return (0, T.jsxs)(`div`, {
    className: `inline-select mz-multi`,
    ref,
    children: [
      MzX(`span`, { className: `mz-multi-label` }, label),
      (0, T.jsxs)(`button`, {
        type: `button`, className: `mz-multi-btn`, "aria-expanded": open, onClick: () => setOpen(!open),
        children: [MzX(`span`, {}, txt), MzX(`i`, { "aria-hidden": `true` }, `▾`)]
      }),
      open && (0, T.jsxs)(`div`, {
        className: `mz-multi-pop`, role: `listbox`, "aria-multiselectable": `true`,
        children: [
          options.length > 8 && MzX(`input`, { type: `search`, placeholder: `Procurar variedade`, value: q, onChange: (e) => setQ(e.target.value), autoFocus: !0 }),
          (0, T.jsxs)(`div`, {
            className: `mz-multi-actions`,
            children: [
              MzX(`button`, { type: `button`, onClick: () => onChange([]) }, `Todas`),
              MzX(`small`, {}, `Escolha uma ou várias`)
            ]
          }),
          MzX(`div`, { className: `mz-multi-list` }, shown.map((o) =>
            (0, T.jsxs)(`label`, {
              children: [MzX(`input`, { type: `checkbox`, checked: sel.includes(o), onChange: () => flip(o) }), MzX(`span`, {}, o)]
            }, o)
          ))
        ]
      })
    ]
  });
}

/* ---------- relatório: cesto de gráficos ---------- */
var MzRep = {
  items: MzStore(`mz-report-items`, []),
  meta: MzStore(`mz-report-meta`, { title: `Observatório Maizoryza - Relatório`, intro: `` }),
  l: new Set(),
  ping() { this.l.forEach((f) => f()); },
  save() {
    MzKeep(`mz-report-meta`, this.meta);
    this.persisted = MzKeep(`mz-report-items`, this.items);
    this.ping();
  },
  add(it) { this.items = [...this.items, it]; this.save(); },
  remove(id) { this.items = this.items.filter((x) => x.id !== id); this.save(); },
  move(id, d) {
    let i = this.items.findIndex((x) => x.id === id), j = i + d;
    if (i < 0 || j < 0 || j >= this.items.length) return;
    let a = [...this.items];
    [a[i], a[j]] = [a[j], a[i]];
    this.items = a; this.save();
  },
  note(id, txt) { this.items = this.items.map((x) => (x.id === id ? { ...x, note: txt } : x)); this.save(); },
  clear() { this.items = []; this.save(); },
  persisted: !0
};
function MzUseRep() {
  let [, f] = (0, l.useState)(0);
  (0, l.useEffect)(() => { let g = () => f((x) => x + 1); MzRep.l.add(g); return () => { MzRep.l.delete(g); }; }, []);
  return MzRep;
}
var MzSvgProps = [`fill`, `fill-opacity`, `stroke`, `stroke-width`, `stroke-opacity`, `stroke-dasharray`, `stroke-linecap`, `stroke-linejoin`, `opacity`, `font-family`, `font-size`, `font-weight`, `font-style`, `text-anchor`, `dominant-baseline`, `alignment-baseline`, `letter-spacing`, `visibility`, `display`, `paint-order`];
async function MzToDataUrl(url) {
  try {
    let b = await (await fetch(url)).blob();
    return await new Promise((ok) => { let r = new FileReader(); r.onload = () => ok(r.result); r.onerror = () => ok(url); r.readAsDataURL(b); });
  } catch {
    return url;
  }
}
async function MzSvgPng(svg) {
  let box = svg.getBoundingClientRect(), w = Math.round(box.width), h = Math.round(box.height);
  if (w < 60 || h < 40) return null;
  let copy = svg.cloneNode(!0), live = [svg, ...svg.querySelectorAll(`*`)], dead = [copy, ...copy.querySelectorAll(`*`)];
  live.forEach((el, i) => {
    let cs = getComputedStyle(el), st = MzSvgProps.map((p) => `${p}:${cs.getPropertyValue(p)}`).join(`;`);
    dead[i].setAttribute(`style`, st);
  });
  copy.setAttribute(`xmlns`, `http://www.w3.org/2000/svg`);
  copy.setAttribute(`width`, w);
  copy.setAttribute(`height`, h);
  if (!copy.getAttribute(`viewBox`)) copy.setAttribute(`viewBox`, `0 0 ${w} ${h}`);
  for (let im of copy.querySelectorAll(`image`)) {
    let href = im.getAttribute(`href`) || im.getAttributeNS(`http://www.w3.org/1999/xlink`, `href`);
    if (href && !href.startsWith(`data:`)) im.setAttribute(`href`, await MzToDataUrl(new URL(href, document.baseURI).href));
  }
  let txt = new XMLSerializer().serializeToString(copy), url = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(txt)}`;
  return await new Promise((ok) => {
    let img = new Image();
    img.onload = () => {
      try {
        let c = document.createElement(`canvas`), k = 2;
        c.width = w * k; c.height = h * k;
        let g = c.getContext(`2d`);
        g.fillStyle = `#fff`; g.fillRect(0, 0, c.width, c.height);
        g.scale(k, k); g.drawImage(img, 0, 0, w, h);
        ok({ src: c.toDataURL(`image/png`), w, h });
      } catch {
        ok(null);
      }
    };
    img.onerror = () => ok(null);
    img.src = url;
  });
}
function MzFiltersNow(section) {
  let out = [], seen = new Set();
  let take = (lab, val) => { let k = `${lab}: ${val}`; lab && val && !seen.has(k) && (seen.add(k), out.push(k)); };
  document.querySelectorAll(`aside label`).forEach((lb) => {
    let s = lb.querySelector(`select`);
    if (!s || lb.closest(`[hidden]`)) return;
    take(lb.childNodes[0]?.textContent?.trim() || lb.textContent.replace(s.textContent, ``).trim(), s.selectedOptions[0]?.textContent?.trim());
  });
  section.querySelectorAll(`label`).forEach((lb) => {
    let s = lb.querySelector(`select`);
    s && take(lb.childNodes[0]?.textContent?.trim(), s.selectedOptions[0]?.textContent?.trim());
  });
  section.querySelectorAll(`.mz-multi`).forEach((m) => take(m.querySelector(`.mz-multi-label`)?.textContent, m.querySelector(`.mz-multi-btn span`)?.textContent));
  return out;
}
async function MzSnap(section) {
  let clone = section.cloneNode(!0);
  let liveSvgs = Array.from(section.querySelectorAll(`svg`)), deadSvgs = Array.from(clone.querySelectorAll(`svg`));
  for (let i = 0; i < liveSvgs.length; i++) {
    let png = await MzSvgPng(liveSvgs[i]);
    if (png && deadSvgs[i]?.parentNode) {
      let img = document.createElement(`img`);
      img.className = `mz-rep-img`;
      img.src = png.src;
      img.width = png.w;
      img.setAttribute(`data-h`, png.h);
      img.alt = ``;
      deadSvgs[i].replaceWith(img);
    }
  }
  clone.querySelectorAll(`.mz-head-tools,.info-wrap,.info-tooltip,.excel-download,.mz-rep-btn,.mz-variety-filters,.mz-head-filters select,input,textarea,.chart-tooltip`).forEach((n) => n.remove());
  clone.querySelectorAll(`select`).forEach((s) => {
    let sp = document.createElement(`span`);
    sp.className = `mz-rep-sel`;
    sp.textContent = s.selectedOptions[0]?.textContent ?? ``;
    s.replaceWith(sp);
  });
  clone.querySelectorAll(`[id]`).forEach((n) => n.removeAttribute(`id`));
  clone.querySelectorAll(`button`).forEach((b) => b.setAttribute(`tabindex`, `-1`));
  let nav = document.querySelector(`.top-panel-nav button.active b`);
  return {
    id: `r${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`,
    added: new Date().toISOString(),
    page: nav ? nav.textContent.trim() : ``,
    num: section.querySelector(`.chart-number`)?.textContent?.trim() ?? ``,
    title: section.querySelector(`h2`)?.textContent?.trim() ?? `Gráfico`,
    filters: MzFiltersNow(section),
    html: clone.innerHTML,
    note: ``
  };
}
function MzRepBtn() {
  let [st, setSt] = (0, l.useState)(`idle`);
  let click = async (ev) => {
    let sec = ev.currentTarget.closest(`section.visual-card`) || ev.currentTarget.closest(`section`);
    if (!sec || st === `busy`) return;
    setSt(`busy`);
    try {
      MzRep.add(await MzSnap(sec));
      setSt(`ok`);
    } catch (e) {
      console.error(e);
      setSt(`err`);
    }
    setTimeout(() => setSt(`idle`), 2200);
  };
  return MzX(`button`, {
    type: `button`, className: `mz-rep-btn${st === `ok` ? ` is-ok` : ``}`, onClick: click,
    title: `Junta este gráfico, com os filtros atuais, ao relatório`
  }, st === `busy` ? `A juntar…` : st === `ok` ? `✓ No relatório` : st === `err` ? `Não foi possível` : `+ Relatório`);
}
function MzRepPill({ page, go }) {
  let r = MzUseRep();
  if (!r.items.length || page === `reports`) return null;
  return (0, T.jsxs)(`button`, {
    type: `button`, className: `mz-rep-pill`, onClick: () => go(`reports`),
    children: [MzX(`b`, {}, r.items.length), ` ${r.items.length === 1 ? `gráfico` : `gráficos`} no relatório `, MzX(`i`, {}, `→`)]
  });
}
function MzEsc(t) {
  return String(t ?? ``).replace(/[&<>"]/g, (c) => ({ "&": `&amp;`, "<": `&lt;`, ">": `&gt;`, '"': `&quot;` })[c]);
}
var MzWordCss = `body{font-family:Calibri,Arial,sans-serif;font-size:11pt;color:#2c2c2b}h1{font-size:20pt;color:#00612f;margin:0 0 4pt}h2{font-size:14pt;color:#00612f;margin:18pt 0 4pt}p{margin:4pt 0}.meta{color:#62625f;font-size:9pt}.note{border-left:3pt solid #eaab00;padding-left:6pt;margin:6pt 0}table{border-collapse:collapse;margin:6pt 0;font-size:9pt}th,td{border:1px solid #dddcd5;padding:2pt 5pt;text-align:left}th{background:#f4f5ef}.src{font-size:8.5pt;color:#62625f}`;
function MzWordBody(item) {
  let box = document.createElement(`div`);
  box.innerHTML = item.html;
  box.querySelectorAll(`.visual-head,.mz-toc,button,.mz-rep-sel`).forEach((n) => n.remove());
  let parts = [];
  let walk = (n) => {
    for (let c of Array.from(n.children)) {
      if (c.tagName === `IMG` && c.classList.contains(`mz-rep-img`)) {
        let w = Math.min(Number(c.getAttribute(`width`)) || 600, 640), h = Math.round(w * (Number(c.getAttribute(`data-h`)) || 400) / (Number(c.getAttribute(`width`)) || 600));
        parts.push(`<p><img src="${c.getAttribute(`src`)}" width="${w}" height="${h}"></p>`);
      } else if (c.tagName === `TABLE`) {
        let t = c.cloneNode(!0);
        t.querySelectorAll(`.mz-sort-ico`).forEach((x) => x.remove());
        t.querySelectorAll(`*`).forEach((x) => { x.removeAttribute(`class`); x.removeAttribute(`style`); });
        parts.push(t.outerHTML);
      } else if (c.classList.contains(`chart-source`)) {
        parts.push(`<p class="src">${MzEsc(c.textContent.replace(/\s+/g, ` `).trim())}</p>`);
      } else if (/^(P|SMALL)$/.test(c.tagName) && c.textContent.trim()) {
        parts.push(`<p class="meta">${MzEsc(c.textContent.trim())}</p>`);
      } else {
        walk(c);
      }
    }
  };
  walk(box);
  return parts.join(``);
}
async function MzWordExport(items, meta) {
  let logo = await MzToDataUrl(new URL(`maizoryza-logo.png`, document.baseURI).href);
  let html = `<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta charset="utf-8"><title>${MzEsc(meta.title)}</title><style>${MzWordCss}</style></head><body>`;
  html += logo.startsWith(`data:`) ? `<p><img src="${logo}" width="180" height="35"></p>` : ``;
  html += `<h1>${MzEsc(meta.title)}</h1><p class="meta">${MzEsc(new Date().toLocaleDateString(`pt-PT`))} - Observatório de Preços do Arroz</p>`;
  meta.intro && (html += meta.intro.split(/\n+/).map((t) => `<p>${MzEsc(t)}</p>`).join(``));
  items.forEach((it, i) => {
    html += `<h2>${i + 1}. ${MzEsc(it.title)}</h2><p class="meta">${MzEsc([it.page, ...(it.filters ?? [])].filter(Boolean).join(` - `))}</p>`;
    html += MzWordBody(it);
    it.note && (html += it.note.split(/\n+/).map((t) => `<p class="note">${MzEsc(t)}</p>`).join(``));
  });
  html += `</body></html>`;
  /* MHTML: o Word abre-o como documento e mostra as imagens, que vão em partes próprias. */
  let n = 0, parts = [], bnd = `----=_MzPart_${Date.now()}`;
  html = html.replace(/src="data:(image\/[a-z+]+);base64,([^"]+)"/g, (m, type, b64) => {
    n++;
    let loc = `file:///C:/mz/img${n}.${type.includes(`png`) ? `png` : type.includes(`jpeg`) ? `jpg` : `png`}`;
    parts.push(`--${bnd}\r\nContent-Location: ${loc}\r\nContent-Transfer-Encoding: base64\r\nContent-Type: ${type}\r\n\r\n${b64.replace(/.{76}/g, `$&\r\n`)}\r\n`);
    return `src="${loc}"`;
  });
  let enc = (t) => { let b = new TextEncoder().encode(t), s = ``; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s).replace(/.{76}/g, `$&\r\n`); };
  let mht = `MIME-Version: 1.0\r\nContent-Type: multipart/related; boundary="${bnd}"; type="text/html"\r\n\r\n--${bnd}\r\nContent-Location: file:///C:/mz/relatorio.htm\r\nContent-Transfer-Encoding: base64\r\nContent-Type: text/html; charset="utf-8"\r\n\r\n${enc(html)}\r\n${parts.join(``)}--${bnd}--\r\n`;
  let a = document.createElement(`a`);
  a.href = URL.createObjectURL(new Blob([mht], { type: `application/msword` }));
  a.download = `${(meta.title || `relatorio`).replace(/[^\p{L}\p{N} _-]+/gu, ``).trim().replace(/[\s-]+/g, `-`).toLowerCase() || `relatorio`}.doc`;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
}
function MzReports({ go }) {
  let r = MzUseRep(), meta = r.meta, [busy, setBusy] = (0, l.useState)(!1);
  let setMeta = (k, v) => { r.meta = { ...r.meta, [k]: v }; r.save(); };
  let today = new Date().toLocaleDateString(`pt-PT`, { day: `2-digit`, month: `long`, year: `numeric` });
  let printPdf = () => {
    document.body.classList.add(`mz-printing`);
    let done = () => { document.body.classList.remove(`mz-printing`); window.removeEventListener(`afterprint`, done); };
    window.addEventListener(`afterprint`, done);
    setTimeout(() => window.print(), 60);
  };
  let word = async () => { setBusy(!0); try { await MzWordExport(r.items, meta); } finally { setBusy(!1); } };
  return (0, T.jsxs)(`div`, {
    className: `mz-reports`,
    children: [
      (0, T.jsxs)(`div`, {
        className: `panel-heading mz-noprint`,
        children: [
          MzX(`div`, { className: `panel-index`, style: { color: `var(--brand-green)` } }, `R`),
          (0, T.jsxs)(`div`, { children: [MzX(`span`, { className: `eyebrow` }, `Partilhar com os produtores`), MzX(`h1`, {}, `Relatório`)] })
        ]
      }),
      (0, T.jsxs)(`section`, {
        className: `mz-rep-ui mz-noprint`,
        children: [
          MzX(`p`, {}, `Em cada gráfico do observatório há um botão «+ Relatório». Esse botão junta aqui o gráfico tal como está, com o país, o ano e os outros filtros escolhidos. Depois escreva o título, uma introdução e comentários, ordene os gráficos e descarregue em PDF ou em Word. No Word pode continuar a editar o texto.`),
          (0, T.jsxs)(`label`, { children: [`Título`, MzX(`input`, { type: `text`, value: meta.title, onChange: (e) => setMeta(`title`, e.target.value) })] }),
          (0, T.jsxs)(`label`, { children: [`Introdução (opcional)`, MzX(`textarea`, { rows: 3, value: meta.intro, onChange: (e) => setMeta(`intro`, e.target.value), placeholder: `Por exemplo, o resumo da semana para os produtores de arroz.` })] }),
          (0, T.jsxs)(`div`, {
            className: `mz-rep-actions`,
            children: [
              MzX(`button`, { type: `button`, className: `mz-btn-main`, disabled: !r.items.length, onClick: printPdf }, `Descarregar PDF`),
              MzX(`button`, { type: `button`, className: `mz-btn-main`, disabled: !r.items.length || busy, onClick: word }, busy ? `A preparar o Word…` : `Descarregar Word`),
              MzX(`button`, { type: `button`, className: `mz-btn-ghost`, disabled: !r.items.length, onClick: () => { window.confirm(`Tirar todos os gráficos do relatório?`) && r.clear(); } }, `Limpar o relatório`)
            ]
          }),
          MzX(`small`, {}, `No PDF, escolha «Guardar como PDF» na janela de impressão. O relatório fica guardado neste browser até o limpar.${r.persisted ? `` : ` Atenção: o relatório é grande demais para ficar guardado e perde-se ao fechar a página.`}`)
        ]
      }),
      r.items.length
        ? (0, T.jsxs)(`article`, {
            className: `mz-report-doc`,
            children: [
              (0, T.jsxs)(`header`, {
                className: `mz-report-cover`,
                children: [
                  MzX(`img`, { src: `./maizoryza-logo.png`, alt: `Maizoryza`, width: 900, height: 175 }),
                  MzX(`h1`, {}, meta.title || `Relatório`),
                  MzX(`p`, { className: `mz-report-date` }, `${today} - Observatório de Preços do Arroz`),
                  meta.intro && MzX(`div`, { className: `mz-report-intro` }, meta.intro.split(/\n+/).map((t, i) => MzX(`p`, { key: i }, t)))
                ]
              }),
              ...r.items.map((it, i) =>
                (0, T.jsxs)(`section`, {
                  className: `mz-rep-item`,
                  children: [
                    (0, T.jsxs)(`div`, {
                      className: `mz-rep-bar mz-noprint`,
                      children: [
                        MzX(`span`, {}, `${i + 1} de ${r.items.length}`),
                        MzX(`button`, { type: `button`, disabled: i === 0, onClick: () => r.move(it.id, -1), title: `Subir` }, `↑`),
                        MzX(`button`, { type: `button`, disabled: i === r.items.length - 1, onClick: () => r.move(it.id, 1), title: `Descer` }, `↓`),
                        MzX(`button`, { type: `button`, onClick: () => r.remove(it.id), title: `Tirar do relatório` }, `✕ Tirar`)
                      ]
                    }),
                    MzX(`h2`, { className: `mz-rep-title` }, `${i + 1}. ${it.title}`),
                    MzX(`p`, { className: `mz-rep-meta` }, [it.page, ...(it.filters ?? [])].filter(Boolean).join(` - `)),
                    MzX(`div`, { className: `mz-rep-body`, dangerouslySetInnerHTML: { __html: it.html } }),
                    MzX(`textarea`, { className: `mz-rep-note-in mz-noprint`, rows: 2, value: it.note ?? ``, placeholder: `Comentário a este gráfico (opcional)`, onChange: (e) => r.note(it.id, e.target.value) }),
                    it.note ? MzX(`div`, { className: `mz-rep-note` }, it.note.split(/\n+/).map((t, k) => MzX(`p`, { key: k }, t))) : null
                  ]
                }, it.id)
              )
            ]
          })
        : (0, T.jsxs)(`div`, {
            className: `empty-state mz-noprint`,
            children: [
              `O relatório ainda não tem gráficos. Abra um painel, escolha os filtros e carregue em «+ Relatório» no gráfico que quer partilhar. `,
              MzX(`button`, { type: `button`, className: `mz-btn-ghost`, onClick: () => go(`prices`) }, `Ir para as Cotações`)
            ]
          })
    ]
  });
}

/* ---------- monitorização das fontes ---------- */
var MzFreq = {
  diaria: { label: `Diária`, ok: 5, warn: 14 },
  semanal: { label: `Semanal`, ok: 10, warn: 21 },
  mensal: { label: `Mensal (cerca de 6 semanas depois do fim do mês)`, ok: 75, warn: 110 },
  mensal_fred: { label: `Mensal`, ok: 75, warn: 110 },
  trimestral: { label: `Trimestral (cerca de 10 semanas depois do fim do trimestre)`, ok: 120, warn: 200 },
  anual: { label: `Anual`, ok: 450, warn: 640 },
  campanha: { label: `Anual, por campanha`, ok: 450, warn: 640 }
};
function MzMaxDate(list) {
  return list.filter(Boolean).map(String).sort().at(-1) ?? null;
}
function MzIsmeaIso(v) {
  let m = /^(\d{2})-(\d{2})-(\d{2})$/.exec(String(v ?? ``));
  return m ? `20${m[3]}-${m[2]}-${m[1]}` : /^\d{4}-\d{2}-\d{2}/.test(String(v ?? ``)) ? String(v).slice(0, 10) : null;
}
function MzMapaWeekEnd(v) {
  let m = /(\d{4}).*semana\s*(\d{1,2})/i.exec(String(v ?? ``));
  if (!m) return null;
  let y = +m[1], w = +m[2], jan4 = new Date(Date.UTC(y, 0, 4));
  let monday = new Date(jan4.getTime() - ((jan4.getUTCDay() + 6) % 7) * 864e5 + (w - 1) * 7 * 864e5);
  return new Date(monday.getTime() + 6 * 864e5).toISOString().slice(0, 10);
}
function MzMonitorRows(e) {
  let q = e.quotes ?? {}, cc = e.crop_comparison ?? {}, inp = e.inputs ?? {}, mp = q.market_prices?.records ?? [];
  let S = (o) => o;
  let year = (y) => (y == null ? null : `${y}-12-31`);
  let rows = [
    S({ src: `Eurostat - produção vegetal (apro_cpsh1)`, used: `Painéis 1 e 7. Produção, área e produtividade`, freq: `anual`, period: String(e.production?.metadata?.latest_complete_year ?? `—`), ref: year(e.production?.metadata?.latest_complete_year), got: e.production?.metadata?.updated, how: `ficheiro`, url: e.production?.metadata?.source_url }),
    S({ src: `Eurostat Comext - comércio externo (DS-045409)`, used: `Painéis 1, 3 e 7. Importações, exportações, parceiros e valor unitário`, freq: `mensal`, period: e.trade?.monthly_latest ?? `—`, ref: e.trade?.monthly_latest ? MzMonthEnd(+e.trade.monthly_latest.slice(0, 4), +e.trade.monthly_latest.slice(5, 7)) : null, got: e.metadata?.generated_at, how: `ficheiro`, url: e.trade?.source_url }),
    S({ src: `UN Comtrade - comércio da UE em dólares`, used: `Painel 3. Comércio da UE com o resto do mundo`, freq: `anual`, period: String(e.trade?.comtrade_eu?.latest_year ?? `—`), ref: year(e.trade?.comtrade_eu?.latest_year), got: e.metadata?.generated_at, how: `ficheiro`, url: e.trade?.comtrade_eu?.source_url }),
    S({ src: `INE - balanço de aprovisionamento do arroz`, used: `Painel 2. Consumo humano e autoaprovisionamento`, freq: `campanha`, period: e.national_consumption?.records?.[0]?.campaign ?? `—`, ref: e.national_consumption?.records?.[0]?.year != null ? `${e.national_consumption.records[0].year + 1}-06-30` : null, got: e.national_consumption?.metadata?.updated, how: `ficheiro`, url: e.national_consumption?.records?.[0]?.source_url }),
    S({ src: `Eurostat - população (demo_pjan)`, used: `Painel 2. Consumo por habitante`, freq: `anual`, period: String(MzMaxDate((e.population?.records ?? []).map((r) => r.year)) ?? `—`), ref: year(MzMaxDate((e.population?.records ?? []).map((r) => r.year))), got: e.metadata?.generated_at, how: `ficheiro`, url: e.population?.metadata?.source_url }),
    S({ src: `Eurostat - preços de venda na produção (apri_ap_crpouta)`, used: `Painéis 1 e 7. Preço ao produtor`, freq: `anual`, period: String(cc.producer_prices?.metadata?.latest_year ?? `—`), ref: null, got: `2025-05-15`, how: `ficheiro`, url: cc.producer_prices?.metadata?.source_url, closed: `Série encerrada pelo Eurostat em 2024 (2000-2024). Ainda não existe série nova de preços de venda na produção.` }),
    S({ src: `IFAP, Ente Nazionale Risi e RAIF - área por variedade`, used: `Painel 1. Área de arroz por variedade`, freq: `campanha`, period: [`PT`, `IT`, `ES`].map((g) => `${g} ${MzMaxDate((cc.rice_varieties?.records ?? []).filter((r) => r.geo === g).map((r) => r.year)) ?? `—`}`).join(`, `), ref: year(Math.min(...[`PT`, `IT`, `ES`].map((g) => +MzMaxDate((cc.rice_varieties?.records ?? []).filter((r) => r.geo === g).map((r) => r.year)) || 0))), got: e.metadata?.generated_at, how: `ficheiro`, url: cc.metadata?.ifap_source_url }),
    S({ src: `Comissão Europeia (DG AGRI) - preços do arroz`, used: `Painel 5. Cotações do arroz por fase e tipo`, freq: `semanal`, period: MzDay(MzMaxDate((q.ec_rice?.rows ?? []).map((r) => r[1]))), ref: MzMaxDate((q.ec_rice?.rows ?? []).map((r) => r[1])), got: q.ec_rice?.retrieved, how: `ficheiro`, url: q.ec_rice?.portal_url }),
    S({ src: `Comissão Europeia (DG AGRI) - cereais e oleaginosas`, used: `Painel 5. Últimas cotações de cereais e girassol`, freq: `semanal`, period: MzDay(MzMaxDate(mp.filter((r) => r.source === `Comissão Europeia` && r.crop !== `rice`).map((r) => r.date))), ref: MzMaxDate(mp.filter((r) => r.source === `Comissão Europeia` && r.crop !== `rice`).map((r) => r.date)), got: q.market_prices?.retrieved, how: `script`, url: `https://agridata.ec.europa.eu/extensions/DashboardCereals/ExtCerealsPrice.html` }),
    S({ src: `ISMEA Mercati`, used: `Painel 5. Cotações em Itália`, freq: `semanal`, period: MzDay(MzMaxDate(mp.filter((r) => r.source === `ISMEA`).map((r) => MzIsmeaIso(r.date)))), ref: MzMaxDate(mp.filter((r) => r.source === `ISMEA`).map((r) => MzIsmeaIso(r.date))), got: q.market_prices?.retrieved, how: `script`, url: `https://www.ismeamercati.it` }),
    S({ src: `MAPA - preços médios nacionais`, used: `Painel 5. Cotações em Espanha`, freq: `semanal`, period: MzMaxDate(mp.filter((r) => r.source === `MAPA`).map((r) => r.date)) ?? `—`, ref: MzMapaWeekEnd(MzMaxDate(mp.filter((r) => r.source === `MAPA`).map((r) => r.date))), got: e.metadata?.sources_updated?.mapa ?? e.metadata?.generated_at, how: `ficheiro`, url: `https://www.mapa.gob.es/es/estadistica/temas/estadisticas-agrarias/economia/precios-medios-nacionales/` }),
    S({ src: `Lonja de Sevilla`, used: `Painel 5. Cotações em Espanha`, freq: `semanal`, period: MzDay(q.sevilla?.session_date), ref: q.sevilla?.session_date, got: q.market_prices?.retrieved, how: `script`, url: q.sevilla?.url }),
    S({ src: `Lonja de Salamanca`, used: `Painel 5. Milho e girassol em Espanha`, freq: `semanal`, period: MzDay(MzMaxDate(Object.values(q.salamanca?.series ?? {}).map((s) => s.at(-1)?.[0]))), ref: MzMaxDate(Object.values(q.salamanca?.series ?? {}).map((s) => s.at(-1)?.[0])), got: q.salamanca?.retrieved, how: `ficheiro`, url: q.salamanca?.url }),
    S({ src: `Lonja de Binéfar`, used: `Painel 5. Milho, cevada e trigo em Espanha`, freq: `semanal`, period: MzDay(q.binefar?.rows?.at(-1)?.date), ref: q.binefar?.rows?.at(-1)?.date, got: q.binefar?.retrieved, how: `script`, url: q.binefar?.url }),
    S({ src: `CME Group - futuros (CBOT)`, used: `Painel 5. Futuros de milho, arroz, trigo e soja`, freq: `diaria`, period: MzDay(MzMaxDate((q.cme?.rows ?? []).map((r) => r.trade_date))), ref: MzMaxDate((q.cme?.rows ?? []).map((r) => r.trade_date)), got: q.cme?.retrieved, how: `ficheiro`, url: `https://www.cmegroup.com` }),
    S({ src: `FRED / FMI - preços globais`, used: `Painel 5. Referências globais em dólares`, freq: `mensal_fred`, period: (MzMaxDate((cc.trading?.observations ?? []).map((r) => r.date)) ?? `—`).slice(0, 7), ref: (() => { let d = MzMaxDate((cc.trading?.observations ?? []).map((r) => r.date)); return d ? MzMonthEnd(+d.slice(0, 4), +d.slice(5, 7)) : null; })(), got: e.metadata?.generated_at, how: `ficheiro`, url: cc.trading?.source_url }),
    S({ src: `Banco de Portugal - câmbio EUR/USD`, used: `Conversão de dólares em euros`, freq: `diaria`, period: MzDay(e.metadata?.exchange_rate?.date), ref: e.metadata?.exchange_rate?.date, got: e.metadata?.exchange_rate?.updated_at, how: `ficheiro`, url: e.metadata?.exchange_rate?.source_url }),
    S({ src: `Eurostat - índices de preços dos meios de produção (apri_pi_inq)`, used: `Painel 6. Índice de preços dos inputs`, freq: `trimestral`, period: (MzMaxDate((inp.index_quarterly ?? []).map((r) => r.period)) ?? `—`).replace(`-Q`, `, T`), ref: (() => { let p = MzMaxDate((inp.index_quarterly ?? []).map((r) => r.period)); return p ? MzMonthEnd(+p.slice(0, 4), +p.slice(-1) * 3) : null; })(), got: inp.index_updated, how: `ficheiro`, url: inp.index_source_url }),
    S({ src: `Eurostat - preços dos meios de produção (apri_ap_ina)`, used: `Painel 6. Preços anuais da ureia e da energia`, freq: `anual`, period: String(MzMaxDate((inp.absolute?.rows ?? []).map((r) => r.year)) ?? `—`), ref: null, got: inp.absolute?.updated, how: `ficheiro`, url: inp.absolute?.source_url, closed: `Sem atualização desde 15/05/2025. O Eurostat passou a publicar estes preços na nova recolha apri_aip, usada no gráfico de 2025.` }),
    S({ src: `Eurostat - nova recolha de preços dos inputs (apri_aip)`, used: `Painel 6. Preços pagos em 2025`, freq: `anual`, period: String(MzMaxDate((inp.survey_2025?.rows ?? []).map((r) => r.year)) ?? `—`), ref: year(MzMaxDate((inp.survey_2025?.rows ?? []).map((r) => r.year))), got: e.metadata?.generated_at, how: `ficheiro`, url: inp.survey_2025?.source_url }),
    S({ src: `Comissão Europeia (DG AGRI) - adubos`, used: `Painel 6. Preço europeu do azoto, fósforo e potássio`, freq: `mensal_fred`, period: inp.fertiliser_eu?.rows?.at(-1)?.date ?? `—`, ref: inp.fertiliser_eu?.rows?.at(-1)?.date ? MzMonthEnd(+inp.fertiliser_eu.rows.at(-1).date.slice(0, 4), +inp.fertiliser_eu.rows.at(-1).date.slice(5, 7)) : null, got: e.metadata?.generated_at, how: `ficheiro`, url: inp.fertiliser_eu?.source_url }),
    S({ src: `Terre-net - mercados agrícolas`, used: `Painel 6. Cotações do dia em França`, freq: `diaria`, period: MzDay(inp.terre_net?.consulted), ref: inp.terre_net?.consulted, got: inp.terre_net?.consulted, how: `ficheiro`, url: inp.terre_net?.url })
  ];
  let retail = e.retail;
  retail && (retail.chains ?? []).forEach((ch, i) => {
    let key = Object.keys(retail.errors ?? {}).find((k) => ch.toLowerCase().replace(/[^a-z]/g, ``).startsWith(k.replace(/[^a-z]/g, ``).slice(0, 6)));
    rows.push({ src: `${ch} - loja online`, used: `Painel 4. Preços no retalho`, freq: `semanal`, period: MzDay(retail.chain_dates?.[i]), ref: retail.chain_dates?.[i], got: retail.retrieved, how: `retalho`, url: retail.chain_urls?.[i], error: key ? retail.errors[key] : null });
  });
  return rows.map((r) => {
    let f = MzFreq[r.freq], age = r.ref ? MzDaysSince(r.ref) : r.refFrom === `got` ? MzDaysSince(r.got) : null, st;
    if (r.closed) st = { k: `closed`, t: `Série encerrada`, why: r.closed };
    else if (r.error && age != null && age > f.ok) st = { k: `alert`, t: `Recolha falhou`, why: `Última tentativa devolveu um erro (${r.error.split(`:`)[0]}).` };
    else if (age == null) st = { k: `warn`, t: `Por verificar`, why: `Não foi possível ler a data do último dado.` };
    else if (age <= f.ok) st = { k: `ok`, t: `Em dia`, why: `` };
    else if (age <= f.warn) st = { k: `warn`, t: `Atenção`, why: `Pode haver valores mais recentes na fonte.` };
    else st = { k: `alert`, t: `Desatualizada`, why: `Já devia haver valores mais recentes.` };
    return { ...r, freqLabel: f.label, age, st };
  });
}
var MzHow = {
  retalho: `Automática, às segundas-feiras`,
  script: `À mão, com update_market_quotes.py`,
  ficheiro: `À mão, ao regenerar o ficheiro de dados`
};
function MzMonitorSummary(e) {
  let rows = MzMonitorRows(e), c = (k) => rows.filter((r) => r.st.k === k).length;
  return { rows, ok: c(`ok`), warn: c(`warn`), alert: c(`alert`), closed: c(`closed`) };
}
function MzMonitor({ data: e, go }) {
  let { rows, ok, warn, alert, closed } = MzMonitorSummary(e);
  let [only, setOnly] = (0, l.useState)(`all`);
  let shown = rows.filter((r) => only === `all` || r.st.k === only || (only === `alert` && r.st.k === `warn`));
  let order = { alert: 0, warn: 1, closed: 2, ok: 3 };
  shown = [...shown].sort((a, b) => order[a.st.k] - order[b.st.k]);
  return (0, T.jsxs)(`div`, {
    className: `mz-monitor`,
    children: [
      (0, T.jsxs)(`div`, {
        className: `panel-heading`,
        children: [
          MzX(`div`, { className: `panel-index`, style: { color: `var(--brand-green)` } }, `M`),
          (0, T.jsxs)(`div`, { children: [MzX(`span`, { className: `eyebrow` }, `Monitorização`), MzX(`h1`, {}, `Estado de atualização das fontes`)] })
        ]
      }),
      (0, T.jsxs)(`p`, {
        className: `inline-warning`,
        children: [
          `O observatório lê um ficheiro de dados (observatory-data.json) e não consulta as fontes em cada visita. Esta página compara o último dado de cada fonte com a periodicidade com que a fonte publica e assinala as que precisam de ser atualizadas. Ficheiro de dados gerado em `,
          MzX(`b`, {}, MzDay(e.metadata?.generated_at)),
          `, com acrescentos posteriores nas cotações e no retalho.`
        ]
      }),
      (0, T.jsxs)(`div`, {
        className: `mz-mon-kpis`,
        role: `group`,
        "aria-label": `Filtrar por estado`,
        children: [
          [`all`, `Todas`, rows.length], [`ok`, `Em dia`, ok], [`alert`, `Atenção ou desatualizadas`, warn + alert], [`closed`, `Séries encerradas`, closed]
        ].map(([k, t, n]) =>
          (0, T.jsxs)(`button`, { type: `button`, className: `mz-mon-kpi is-${k}${only === k ? ` active` : ``}`, onClick: () => setOnly(k), children: [MzX(`b`, {}, n), MzX(`span`, {}, t)] }, k)
        )
      }),
      MzX(`div`, { className: `mz-scroll` },
        (0, T.jsx)(MzSortTable, {
          className: `quote-table mz-mon-table`,
          children: (0, T.jsxs)(T.Fragment, {
            children: [
              MzX(`thead`, {}, (0, T.jsxs)(`tr`, { children: [`Estado`, `Fonte e onde é usada`, `Periodicidade da fonte`, `Último dado`, `Dias`, `Como se atualiza`].map((h) => MzX(`th`, { key: h }, h)) })),
              MzX(`tbody`, {}, shown.map((r) =>
                (0, T.jsxs)(`tr`, {
                  className: `mz-mon-${r.st.k}`,
                  children: [
                    MzX(`td`, { "data-label": `Estado`, "data-sort": order[r.st.k] }, (0, T.jsxs)(`span`, { children: [(0, T.jsxs)(`span`, { className: `mz-mon-badge is-${r.st.k}`, children: [MzX(`i`, { "aria-hidden": `true` }), r.st.t] }), r.st.why ? MzX(`small`, { className: `mz-mon-why` }, r.st.why) : null] })),
                    MzX(`td`, { "data-label": `Fonte` }, (0, T.jsxs)(`span`, { children: [r.url ? MzX(`a`, { href: r.url, target: `_blank`, rel: `noreferrer` }, r.src) : r.src, MzX(`small`, { className: `mz-mon-why` }, r.used)] })),
                    MzX(`td`, { "data-label": `Periodicidade` }, r.freqLabel),
                    MzX(`td`, { "data-label": `Último dado`, "data-sort": r.ref ?? `` }, (0, T.jsxs)(`span`, { children: [String(r.period).replace(/ · /g, ` - `), r.got ? MzX(`small`, { className: `mz-mon-why` }, `Recolhido em ${MzDay(r.got)}`) : null] })),
                    MzX(`td`, { className: `num`, "data-label": `Dias`, "data-sort": r.age ?? `` }, r.age == null ? `—` : String(r.age)),
                    MzX(`td`, { "data-label": `Como se atualiza` }, MzHow[r.how])
                  ]
                }, r.src)
              ))
            ]
          })
        })
      ),
      MzX(`p`, { className: `visual-method` }, `Regras. Fonte semanal em dia até 10 dias depois da data da última cotação, atenção até 21 dias. Fonte mensal em dia até 75 dias depois do fim do mês, atenção até 110 dias. Fonte trimestral em dia até 120 dias depois do fim do trimestre. Fonte anual em dia até cerca de 15 meses depois do fim do ano. Uma série encerrada pela fonte não tem atualização possível e fica assinalada à parte.`),
      MzX(`button`, { type: `button`, className: `mz-btn-ghost`, onClick: () => go(`home`) }, `← Voltar à página inicial`)
    ]
  });
}

/* ---------- página inicial ---------- */
var MzHomeDesc = {
  production: `Produção, área, produtividade, variedades e preço pago ao produtor`,
  consumption: `Consumo humano de arroz e grau de autoaprovisionamento`,
  trade: `Importações, exportações, parceiros e valor unitário`,
  retail: `Preço do arroz nos supermercados online em Portugal, todas as semanas`,
  prices: `Cotações semanais do arroz e de outras culturas, por país e por fonte`,
  inputs: `Preços de adubos, energia e outros custos de produção`,
  crops: `Produção, comércio e preço ao produtor do arroz e de outras oito culturas`
};
function MzHomeCard({ page, go }) {
  let a = oe[page];
  return (0, T.jsxs)(`button`, {
    type: `button`, onClick: () => go(page), className: `panel-card mz-home-card`, style: { "--panel-color": a.color },
    children: [
      MzX(`span`, {}, Number(a.number)),
      MzX(`h2`, {}, a.navTitle ?? a.title),
      MzX(`p`, {}, MzHomeDesc[page]),
      (0, T.jsxs)(`b`, { children: [`Abrir o painel `, MzX(`i`, {}, `→`)] })
    ]
  }, page);
}
function MzHomeLauncher({ go }) {
  return (0, T.jsxs)(`section`, {
    className: `mz-home-launcher`, "aria-label": `Painéis do observatório`,
    children: [
      MzX(`p`, { className: `mz-home-guide` }, `O observatório tem sete painéis. Os painéis 1 a 4 tratam só do arroz. Os painéis 5 a 7 juntam o arroz e outras culturas. Escolha um painel para o abrir. No início de cada painel está a lista dos gráficos, com ligação direta a cada um.`),
      MzX(`h2`, { className: `mz-home-group` }, `Arroz`),
      MzX(`div`, { className: `mz-home-grid` }, [`production`, `consumption`, `trade`, `retail`].map((p) => (0, T.jsx)(MzHomeCard, { page: p, go }, p))),
      MzX(`h2`, { className: `mz-home-group` }, `Arroz e outras culturas`),
      MzX(`div`, { className: `mz-home-grid is-three` }, [`prices`, `inputs`, `crops`].map((p) => (0, T.jsx)(MzHomeCard, { page: p, go }, p)))
    ]
  });
}
function MzHomeLower({ data: e, go, download }) {
  let r = MzUseRep(), s = MzMonitorSummary(e), bad = s.warn + s.alert;
  return (0, T.jsx)(`section`, {
    className: `home-lower`,
    children: (0, T.jsxs)(`div`, {
      className: `mz-home-tools`,
      children: [
        (0, T.jsxs)(`button`, { type: `button`, className: `excel-download`, onClick: download, children: [`Descarregar inventário das fontes de dados em Excel `, MzX(`span`, {}, `↓`)] }),
        (0, T.jsxs)(`button`, {
          type: `button`, className: `excel-download mz-monitor-btn`, onClick: () => go(`monitor`),
          children: [`Estado de atualização das fontes `, MzX(`em`, { className: bad ? `is-bad` : `is-ok` }, bad ? `${bad} a verificar` : `tudo em dia`), MzX(`span`, {}, `→`)]
        }),
        (0, T.jsxs)(`button`, {
          type: `button`, className: `excel-download`, onClick: () => go(`reports`),
          children: [`Criar relatório em PDF ou Word `, r.items.length ? MzX(`em`, { className: `is-ok` }, `${r.items.length} no relatório`) : null, MzX(`span`, {}, `→`)]
        })
      ]
    })
  });
}

/* ---------- cotações DG AGRI: filtros de origem, condição e praça ---------- */
function MzQuoteKind(stage) {
  let s = String(stage ?? ``);
  return /^Desembarcado|^CIF/.test(s) ? `Importação` : /^Média nacional/.test(s) ? `Média nacional` : /^FOB/.test(s) ? `Exportação` : /^Não definida/.test(s) ? `Não definida` : `Nacional`;
}
function MzMarketQuotes({ records, country, crop: extCrop, num }) {
  let [f, setF] = (0, l.useState)({ c: country, kind: `all`, stage: `all`, market: `all` });
  let st = f.c === country ? f : { c: country, kind: `all`, stage: `all`, market: `all` };
  let put = (k, v) => setF({ ...st, [k]: v });
  let allRows = records
    .filter((row) => row.country_code === country && ((row.source === `Comissão Europeia` && row.crop !== `rice`) || row.crop === `sunflower`))
    .sort((a, b) =>
      (MzQuoteCropLabels[a.crop] ?? a.crop).localeCompare(MzQuoteCropLabels[b.crop] ?? b.crop, `pt`) ||
      a.product.localeCompare(b.product, `pt`) ||
      MzQuoteKind(a.stage).localeCompare(MzQuoteKind(b.stage), `pt`) ||
      a.market.localeCompare(b.market, `pt`));
  if (!allRows.length) return null;
  let activeCrop = extCrop && extCrop !== `all` && allRows.some((row) => row.crop === extCrop) ? extCrop : `all`;
  let cropRows = allRows.filter((row) => activeCrop === `all` || row.crop === activeCrop);
  let uniq = (a) => Array.from(new Set(a)).sort((x, y) => x.localeCompare(y, `pt`));
  let kinds = uniq(cropRows.map((r) => MzQuoteKind(r.stage)));
  let kind = kinds.includes(st.kind) ? st.kind : `all`;
  let byKind = cropRows.filter((r) => kind === `all` || MzQuoteKind(r.stage) === kind);
  let stages = uniq(byKind.map((r) => r.stage));
  let stage = stages.includes(st.stage) ? st.stage : `all`;
  let byStage = byKind.filter((r) => stage === `all` || r.stage === stage);
  let markets = uniq(byStage.map((r) => r.market));
  let market = markets.includes(st.market) ? st.market : `all`;
  let rows = byStage.filter((r) => market === `all` || r.market === market);
  let newest = MzMaxDate(cropRows.map((r) => r.date));
  let old = (d) => newest && /^\d{4}-\d{2}-\d{2}$/.test(String(d)) && (Date.parse(newest) - Date.parse(d)) / 864e5 > 60;
  let sources = Array.from(new Map(rows.map((row) => [row.source, row.source_url])).entries()).map(([label, href]) => ({ label: label === `Comissão Europeia` ? `Comissão Europeia (DG AGRI)` : label, href }));
  let sel = (label, val, opts, k, all) =>
    (0, T.jsxs)(`label`, {
      className: `inline-select`,
      children: [label, MzX(`select`, { value: val, onChange: (e) => put(k, e.target.value) }, [MzX(`option`, { value: `all`, key: `all` }, all), ...opts.map((o) => MzX(`option`, { value: o, key: o }, o))])]
    });
  return (0, T.jsxs)(`section`, {
    className: `visual-card`,
    id: `quotes-eu-cereals`,
    children: [
      (0, T.jsxs)(MzHead, {
        children: [
          (0, T.jsxs)(`div`, {
            children: [
              num ?? null,
              MzX(`h2`, { className: `chart-title` }, `Últimas cotações de cereais e girassol, ${MzCountryPT[country] ?? country}`),
              MzX(`p`, { className: `chart-note` }, `Última cotação publicada por produto, praça e condição de entrega, em €/t.`)
            ]
          })
        ]
      }),
      (0, T.jsxs)(`div`, {
        className: `mz-variety-filters mz-quote-col-filters`,
        role: `group`,
        "aria-label": `Filtros do quadro de cotações`,
        children: [
          kinds.length > 1 && sel(`Tipo de cotação`, kind, kinds, `kind`, `Todos`),
          sel(`Condição`, stage, stages, `stage`, `Todas`),
          sel(`Praça`, market, markets, `market`, `Todas`),
          MzX(`small`, {}, `${rows.length} de ${cropRows.length} cotações`)
        ]
      }),
      MzX(`div`, { className: `mz-scroll` },
        (0, T.jsx)(MzSortTable, {
          className: `quote-table mz-eu-quotes`,
          children: (0, T.jsxs)(T.Fragment, {
            children: [
              MzX(`thead`, {}, (0, T.jsxs)(`tr`, {
                children: [
                  MzX(`th`, {}, `Cultura`), MzX(`th`, {}, `Produto`), MzX(`th`, {}, `Tipo`), MzX(`th`, {}, `Praça`), MzX(`th`, {}, `Condição`),
                  MzX(`th`, {}, `Data`), MzX(`th`, { className: `num` }, `Cotação (€/t)`), MzX(`th`, { className: `num` }, `Variação semanal`)
                ]
              })),
              MzX(`tbody`, {}, rows.map((row) =>
                (0, T.jsxs)(`tr`, {
                  className: old(row.date) ? `mz-old` : ``,
                  children: [
                    MzX(`td`, { "data-label": `Cultura` }, MzQuoteCropLabels[row.crop] ?? row.crop),
                    MzX(`td`, { "data-label": `Produto` }, row.product),
                    MzX(`td`, { "data-label": `Tipo` }, MzX(`span`, { className: `mz-kind is-${MzQuoteKind(row.stage) === `Importação` ? `imp` : MzQuoteKind(row.stage) === `Nacional` ? `nat` : `oth`}` }, MzQuoteKind(row.stage))),
                    MzX(`td`, { "data-label": `Praça` }, row.market),
                    MzX(`td`, { "data-label": `Condição` }, row.stage),
                    MzX(`td`, { "data-label": `Data`, "data-sort": row.date, title: old(row.date) ? `Sem cotação nova há mais de dois meses` : void 0 }, MzQuoteDate(row.date)),
                    MzX(`td`, { className: `num`, "data-label": `Cotação (€/t)` }, row.price_eur_t == null ? `—` : `${N(row.price_eur_t, 1)}`),
                    MzX(`td`, { className: `num`, "data-label": `Variação semanal` }, row.weekly_change_pct == null ? `—` : `${N(row.weekly_change_pct, 1)}%`)
                  ]
                }, `${row.crop}-${row.product}-${row.market}-${row.stage}-${row.date}`)
              ))
            ]
          })
        })
      ),
      MzX(`p`, { className: `visual-method` }, `Tipo de cotação. «Importação» é o cereal desembarcado no porto (por exemplo, Lisboa e Leixões) ou em condição CIF. «Nacional» é o cereal à saída da exploração, do silo ou entregue ao primeiro comprador. A cinzento ficam as cotações sem valor novo há mais de dois meses. No girassol entram a semente, o óleo bruto e o bagaço. Nas cotações da Comissão Europeia (DG AGRI), a data é o início da semana de referência e só aparecem séries com preço publicado desde novembro de 2024. Cada Estado-Membro escolhe as praças e as condições de entrega que comunica, por isso os preços de países diferentes não são diretamente comparáveis.`),
      (0, T.jsx)(B, { links: sources })
    ]
  });
}
