(() => {
  'use strict';

  const SHICHEN = ['子','丑','寅','卯','辰','巳','午','未','申','酉','戌','亥'];
  const STEMS = ['甲','乙','丙','丁','戊','己','庚','辛','壬','癸'];
  const BAGUA = ['☰','☱','☲','☳','☴','☵','☶','☷'];
  const LM = ['正月','二月','三月','四月','五月','六月','七月','八月','九月','十月','冬月','腊月'];
  const LD = ['初一','初二','初三','初四','初五','初六','初七','初八','初九','初十',
    '十一','十二','十三','十四','十五','十六','十七','十八','十九','二十',
    '廿一','廿二','廿三','廿四','廿五','廿六','廿七','廿八','廿九','三十'];

  const PILLAR_KEYS = ['year', 'month', 'day', 'hour'];
  const PILLAR_INFO = {
    year: { name: '年柱', stage: '0–16岁 · 祖荫童年', desc: '掌管祖辈根基、原生家风与早年气运底色。' },
    month: { name: '月柱', stage: '16–32岁 · 提纲月令', desc: '八字提纲所在，主青年事业格局与全局气机旺衰。' },
    day: { name: '日柱', stage: '32–48岁 · 本命夫妻', desc: '日干为本命元神，日支为夫妻宫，定内在心性与伴侣缘分。' },
    hour: { name: '时柱', stage: '48岁后 · 归宿子女', desc: '主子女缘分、后半程格局沉淀与晚年居所归宿。' },
  };

  const WX_ORDER = ['木', '火', '土', '金', '水'];
  const WX_COLORS = { 木: '#4cd9a0', 火: '#ff6b57', 土: '#e6b45c', 金: '#e8e2d5', 水: '#58b4ff' };
  const WX_SHENG = { 木: '火', 火: '土', 土: '金', 金: '水', 水: '木' };
  const WX_KE = { 木: '土', 土: '水', 水: '火', 火: '金', 金: '木' };

  const HISTORY_KEY = 'taixu_bazi_history_v2';
  let GEO_TREE = null;
  let GEO_FLAT = [];
  let COSMOS_VORTEX = false;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const loopback = location.protocol === 'http:' && ['127.0.0.1', 'localhost'].includes(location.hostname);
  const canSend = (location.protocol === 'https:' || loopback) && !document.querySelector('meta[name="taixu-preview"]');
  let busy = false, castShown = false, modalReturn = null, saveEntry = null;
  const requestChart = async (endpoint, body) => {
    if (!canSend) throw new Error('当前连接不允许提交生辰，请先打开本站 HTTPS 正式网址。');
    const response = await fetch(endpoint, {method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify(body), redirect:'error', cache:'no-store', credentials:'same-origin',
      signal:AbortSignal.timeout(15000)});
    const value = await response.json();
    if (!response.ok && !value?.error) throw new Error('服务器暂时无法推演，请稍后重试。');
    return value;
  };
  function coordinate(value, limit, label) {
    const raw = String(value ?? '').trim();
    const n = Number(raw);
    if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(raw) || !Number.isFinite(n) || Math.abs(n) > limit)
      throw new Error(label + '应为 −' + limit + ' 到 ' + limit + ' 之间的数字，0 有效。');
    return n;
  }
  const safeNum = v => Number.isFinite(Number(v)) ? Number(v) : 0;
  const safeWx = v => WX_ORDER.includes(v) ? v : '';

  const STATE = {
    data: null,
    req: null,
    radarMode: 'array',
    selectedWx: null,
    selectedDaYunIdx: 0,
    polarityFilter: 'all',
  };

  const $ = id => document.getElementById(id);
  const pad = n => String(n).padStart(2, '0');
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  /* ================= 1. 全屏星辰云气 Canvas ================= */
  function initCosmosCanvas() {
    const canvas = $('cosmosCanvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let W = 0, H = 0;
    const mouse = { x: -999, y: -999 };
    const stars = [];

    const resize = () => { W = canvas.width = window.innerWidth; H = canvas.height = window.innerHeight; };
    resize();
    window.addEventListener('resize', resize);
    window.addEventListener('mousemove', e => { mouse.x = e.clientX; mouse.y = e.clientY; });

    for (let i = 0; i < 90; i++) {
      stars.push({
        x: Math.random() * W, y: Math.random() * H,
        vx: (Math.random() - 0.5) * 0.28, vy: (Math.random() - 0.5) * 0.28,
        r: Math.random() * 1.8 + 0.5, a: Math.random() * 0.72 + 0.24,
        gold: Math.random() > 0.3, phase: Math.random() * Math.PI * 2,
      });
    }

    const tick = () => {
      ctx.clearRect(0, 0, W, H);
      const cx = W / 2, cy = H / 2;
      if (mouse.x > 0) {
        const mg = ctx.createRadialGradient(mouse.x, mouse.y, 0, mouse.x, mouse.y, 170);
        mg.addColorStop(0, 'rgba(223, 180, 100, 0.09)');
        mg.addColorStop(1, 'rgba(223, 180, 100, 0)');
        ctx.fillStyle = mg; ctx.fillRect(mouse.x - 170, mouse.y - 170, 340, 340);
      }
      for (let i = 0; i < stars.length; i++) {
        const s = stars[i]; s.phase += 0.02;
        if (COSMOS_VORTEX) {
          const dx = cx - s.x, dy = cy - s.y, dist = Math.hypot(dx, dy) || 1;
          s.x += (dx / dist) * 4.5 - (dy / dist) * 4.0;
          s.y += (dy / dist) * 4.5 + (dx / dist) * 4.0;
          if (dist < 24) {
            const ang = Math.random() * Math.PI * 2, rad = Math.max(W, H) * 0.55;
            s.x = cx + Math.cos(ang) * rad; s.y = cy + Math.sin(ang) * rad;
          }
        } else {
          s.x += s.vx; s.y += s.vy;
          if (s.x < 0) s.x = W; if (s.x > W) s.x = 0;
          if (s.y < 0) s.y = H; if (s.y > H) s.y = 0;
        }
        const tw = 0.65 + 0.35 * Math.sin(s.phase);
        ctx.beginPath(); ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fillStyle = s.gold
          ? `rgba(248, 222, 152, ${(s.a * tw).toFixed(2)})`
          : `rgba(140, 200, 255, ${(s.a * tw * 0.85).toFixed(2)})`;
        ctx.fill();
        for (let j = i + 1; j < stars.length; j++) {
          const t = stars[j], d = Math.hypot(s.x - t.x, s.y - t.y);
          if (d < 115) {
            ctx.beginPath(); ctx.moveTo(s.x, s.y); ctx.lineTo(t.x, t.y);
            ctx.strokeStyle = `rgba(223, 180, 100, ${((1 - d / 115) * 0.14).toFixed(3)})`;
            ctx.lineWidth = 0.7; ctx.stroke();
          }
        }
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  /* ================= 2. 首屏可交互天机罗盘（刻度 + 指针指向 + 拖拽拨转） ================= */
  function initHeroCompass() {
    // 72 刻度线
    const ticksEl = $('heroCompassTicks');
    if (ticksEl) {
      let ticks = '';
      for (let i = 0; i < 72; i++) {
        const a = i * 5 * Math.PI / 180;
        const r1 = i % 6 === 0 ? 248 : 255;
        const r2 = 264;
        ticks += `<line x1="${(280 + Math.cos(a) * r1).toFixed(1)}" y1="${(280 + Math.sin(a) * r1).toFixed(1)}" x2="${(280 + Math.cos(a) * r2).toFixed(1)}" y2="${(280 + Math.sin(a) * r2).toFixed(1)}" class="hc-tick"/>`;
      }
      ticksEl.innerHTML = ticks;
    }

    const populate = (cx, cy, rB, rG, rS, elB, elG, elS, cB, cG, cS) => {
      if (elB) elB.innerHTML = SHICHEN.map((ch, i) => {
        const a = (i * 30 - 90) * Math.PI / 180;
        return `<text x="${(cx + Math.cos(a) * rB).toFixed(1)}" y="${(cy + Math.sin(a) * rB + 5).toFixed(1)}" text-anchor="middle" class="${cB}">${ch}</text>`;
      }).join('');
      if (elG) elG.innerHTML = BAGUA.map((ch, i) => {
        const a = (i * 45 - 90) * Math.PI / 180;
        return `<text x="${(cx + Math.cos(a) * rG).toFixed(1)}" y="${(cy + Math.sin(a) * rG + 8).toFixed(1)}" text-anchor="middle" class="${cG}">${ch}</text>`;
      }).join('');
      if (elS) elS.innerHTML = STEMS.map((ch, i) => {
        const a = (i * 36 - 90) * Math.PI / 180;
        return `<text x="${(cx + Math.cos(a) * rS).toFixed(1)}" y="${(cy + Math.sin(a) * rS + 5).toFixed(1)}" text-anchor="middle" class="${cS}">${ch}</text>`;
      }).join('');
    };

    populate(280, 280, 210, 165, 119, $('heroCompassBranches'), $('heroCompassBagua'), $('heroCompassStems'), 'hc-branch', 'hc-bagua', 'hc-stem');
    populate(180, 180, 152, 117, 77, $('ritualBranches'), $('ritualBagua'), $('ritualStems'), 'rc-txt', 'rc-bagua', 'rc-stem');

    // 罗盘四方阵眼：悬停指针自动转动锁定 + 显示密语 + 点击触发
    const needle = $('compassNeedle');
    const loreText = $('compassLoreText');
    document.querySelectorAll('.compass-gate').forEach(btn => {
      const ang = parseFloat(btn.dataset.angle || '0');
      const lore = btn.dataset.lore || '';
      const aim = () => {
        if (needle) needle.style.transform = `rotate(${ang}deg)`;
        if (loreText && lore) loreText.textContent = lore;
      };
      btn.addEventListener('mouseenter', aim);
      btn.addEventListener('focus', aim);
      btn.addEventListener('click', e => {
        e.stopPropagation();
        aim();
        const act = btn.dataset.action;
        if (act === 'single') openModal('singleModal');
        else if (act === 'hepan') openModal('hepanModal');
        else if (act === 'history') setDrawer(true);
        else if (act === 'preset') runQuickPreset();
      });
    });

    $('taijiCoreBtn').addEventListener('click', e => {
      e.stopPropagation();
      openModal('singleModal');
    });

    const arena = $('compassArena'), svg = $('heroCompassSvg');
    let drag = null, currentRot = 0;
    const angle = ev => {
      const r = arena.getBoundingClientRect();
      return Math.atan2(ev.clientY - (r.top + r.height / 2), ev.clientX - (r.left + r.width / 2)) * 180 / Math.PI;
    };
    const rotate = value => {
      currentRot = value;
      svg.style.transform = 'rotate(' + currentRot.toFixed(1) + 'deg)';
      const idx = ((Math.round(-currentRot / 30) % 12) + 12) % 12;
      loreText.textContent = '拨转天机 · 当前指向「' + SHICHEN[idx] + '」位';
      arena.dataset.sector = SHICHEN[idx];
    };
    arena.addEventListener('pointerdown', e => {
      if (drag || !e.isPrimary || e.button !== 0 || e.target.closest('button')) return;
      drag = {id:e.pointerId, value:currentRot-angle(e)};
      arena.setPointerCapture(e.pointerId);
    });
    arena.addEventListener('pointermove', e => { if (drag?.id === e.pointerId) rotate(angle(e)+drag.value); });
    for (const type of ['pointerup','pointercancel','lostpointercapture']) arena.addEventListener(type, e => { if (drag?.id===e.pointerId) drag=null; });
    arena.addEventListener('keydown', e => {
      if (e.target!==arena || !['ArrowLeft','ArrowRight'].includes(e.key)) return;
      e.preventDefault(); rotate(currentRot + (e.key==='ArrowLeft' ? -30 : 30));
    });
  }

  function setDrawer(open) {
    $('historyDrawer').classList.toggle('open', open);
    $('historyDrawer').setAttribute('aria-hidden', String(!open));
    $('historyDrawer').inert = !open;
    $('historyToggle').setAttribute('aria-expanded', String(open));
    if (open) $('historyClose').focus();
  }
  function openModal(id) {
    closeAllModals(false);
    const m = $(id);
    modalReturn = document.activeElement;
    m.classList.add('open');
    m.setAttribute('aria-hidden', 'false'); m.inert = false;
    m.setAttribute('role','dialog'); m.setAttribute('aria-modal','true');
    const title = m.querySelector('h2'); title.id = id + 'Title'; title.tabIndex = -1;
    m.setAttribute('aria-labelledby', title.id); title.focus({preventScroll:true});
  }
  function closeAllModals(restore = true) {
    const had = !!document.querySelector('.glass-modal.open');
    for (const id of ['singleModal', 'hepanModal']) {
      const m = $(id); m.classList.remove('open'); m.setAttribute('aria-hidden', 'true'); m.inert = true;
    }
    if (had && restore && modalReturn?.isConnected) modalReturn.focus();
  }
  function showCompassStage() {
    closeAllModals();
    $('resultsShell').style.display = 'none';
    $('v4SaveBar').hidden = true; saveEntry = null; STATE.req = null; STATE.data = null;
    $('resultWorkspace').style.display = 'none';
    $('hepanResult').style.display = 'none';
    $('btnBackCompass').style.display = 'none';
    const stage = $('compassStage');
    stage.classList.remove('receded', 'hidden-stage');
    window.scrollTo({ top: 0, behavior: reduced.matches ? 'auto' : 'smooth' });
  }
  function enterResultsMode(which) {
    closeAllModals();
    $('compassStage').classList.add('receded');
    $('resultsShell').style.display = 'block';
    $('btnBackCompass').style.display = 'inline-flex';
    $('resultWorkspace').style.display = which === 'single' ? 'block' : 'none';
    $('v4SaveBar').hidden = which !== 'single' || !saveEntry;
    $('hepanResult').style.display = which === 'hepan' ? 'block' : 'none';
    window.scrollTo({ top: 0, behavior: reduced.matches ? 'auto' : 'smooth' });
  }

  function runQuickPreset(index = 0) {
    const dialog = $('sampleDialog');
    if (dialog.open) return;
    dialog.querySelectorAll('details').forEach((section, i) => section.open = i === index);
    dialog.showModal();
  }

  /* ================= 3. 日期精确联动 & 城市速搜 ================= */
  const isLunar = () => document.querySelector('input[name=calendar]:checked').value === 'lunar';
  function fillSelect(sel, items, keepVal) {
    sel.innerHTML = '';
    items.forEach(([v, label]) => sel.add(new Option(label, v)));
    if (keepVal !== undefined && items.some(([v]) => String(v) === String(keepVal))) sel.value = keepVal;
  }
  function rebuildDays() {
    const L = isLunar();
    const y = parseInt($('y').value, 10) || 1990, mo = parseInt($('mo').value, 10) || 5;
    const prev = parseInt($('d').value, 10) || 1;
    const maxD = L ? 30 : new Date(y, mo, 0).getDate();
    const ds = []; for (let d = 1; d <= maxD; d++) ds.push([d, L ? LD[d - 1] : d + ' 日']);
    fillSelect($('d'), ds, Math.min(prev, maxD));
  }
  function buildTimeControls(initDefaults = false) {
    const L = isLunar();
    const prevY = initDefaults ? 1990 : $('y').value;
    const prevMo = initDefaults ? (L ? 4 : 5) : $('mo').value;
    const prevD = initDefaults ? (L ? 26 : 20) : $('d').value;
    const ys = []; for (let y = 2030; y >= 1901; y--) ys.push([y, y + ' 年']); fillSelect($('y'), ys, prevY);
    const ms = []; for (let m = 1; m <= 12; m++) ms.push([m, L ? LM[m - 1] : m + ' 月']); fillSelect($('mo'), ms, prevMo);
    rebuildDays(); if (initDefaults) $('d').value = prevD;
    if ($('h').options.length === 0) {
      const hs = []; for (let h = 0; h < 24; h++) { const sc = SHICHEN[Math.floor(((h + 1) % 24) / 2)]; hs.push([h, `${pad(h)} 时（${sc}时）`]); }
      fillSelect($('h'), hs, 8);
      const mis = []; for (let m = 0; m < 60; m++) mis.push([m, pad(m) + ' 分']); fillSelect($('mi'), mis, 30);
    }
    $('leapBox').style.display = L ? 'inline-flex' : 'none';
    $('calHint').textContent = L ? '按农历年月日选择，若逢闰月请勾选「闰月」。' : '身份证日期多为公历；农历支持闰月勾选。';
  }

  async function loadGeoTree() {
    try {
      GEO_TREE = await (await fetch('/cities.json')).json();
      GEO_FLAT = [];
      Object.entries(GEO_TREE).forEach(([prov, cities]) => {
        Object.entries(cities).forEach(([city, areas]) => {
          Object.entries(areas).forEach(([area, coords]) => {
            const cLabel = (city === '市辖区' || city === '县' || city === '省直辖县级行政区划') ? '' : city;
            GEO_FLAT.push({ prov, city, area, full: `${prov}${cLabel}${area}`, lon: coords[0], lat: coords[1] });
          });
        });
      });
      const pSel = $('prov'); pSel.innerHTML = '';
      Object.keys(GEO_TREE).forEach(k => pSel.add(new Option(k, k)));
      fillCity();
    } catch (e) { showErr('formErr', '地理坐标库加载失败：' + e.message); }
  }
  function fillCity(targetCity, targetArea) {
    const p = $('prov').value, cSel = $('city'); cSel.innerHTML = ''; $('area').innerHTML = '';
    if (!GEO_TREE || !GEO_TREE[p]) return;
    Object.keys(GEO_TREE[p]).forEach(k => cSel.add(new Option(k, k)));
    if (targetCity && GEO_TREE[p][targetCity]) cSel.value = targetCity;
    fillArea(targetArea);
  }
  function fillArea(targetArea) {
    const p = $('prov').value, c = $('city').value, aSel = $('area'); aSel.innerHTML = '';
    if (!GEO_TREE || !GEO_TREE[p] || !GEO_TREE[p][c]) return;
    Object.keys(GEO_TREE[p][c]).forEach(k => aSel.add(new Option(k, k)));
    if (targetArea && GEO_TREE[p][c][targetArea]) aSel.value = targetArea;
    syncCoords();
  }
  function syncCoords() {
    const p = $('prov').value, c = $('city').value, a = $('area').value;
    if (!GEO_TREE || !GEO_TREE[p] || !GEO_TREE[p][c]) return;
    const m = GEO_TREE[p][c], v = m[a] || m[Object.keys(m)[0]];
    if (v) { $('lon').value = Number(v[0]).toFixed(2); $('lat').value = Number(v[1]).toFixed(2); }
  }
  function setupCitySearch() {
    const input = $('citySearch'), box = $('citySuggest');
    input.addEventListener('input', () => {
      delete input.dataset.place;
      const q = input.value.trim();
      if (!q || !GEO_FLAT.length) { box.classList.remove('show'); return; }
      const hits = GEO_FLAT.filter(it => it.full.includes(q)).slice(0, 12);
      box.innerHTML = hits.length
        ? hits.map((it, i) => `<div class="suggest-item" data-idx="${i}"><span>${esc(it.full)}</span><span class="suggest-coord">${it.lon.toFixed(2)}°E</span></div>`).join('')
        : '<div class="suggest-item"><span>未寻得匹配地名</span></div>';
      box.querySelectorAll('.suggest-item[data-idx]').forEach((el, i) => el.addEventListener('click', () => {
        const it = hits[i]; $('prov').value = it.prov; fillCity(it.city, it.area); input.value = it.full; box.classList.remove('show');
      }));
      box.classList.add('show');
    });
    document.addEventListener('click', e => { if (!e.target.closest('.city-search-wrap')) box.classList.remove('show'); });
  }
  function showErr(id, msg) {
    const el = $(id); if (!msg) { el.style.display = 'none'; el.textContent = ''; return; }
    el.textContent = msg; el.style.display = 'block';
  }

  /* ================= 4. 本地命簿 ================= */
  function loadHistory() {
    try {
      const list = JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]');
      return Array.isArray(list) ? list.filter(x => typeof x?.req?.birth === 'string' && ['M','F'].includes(x.req.gender) && ['lunar','solar'].includes(x.req.calendar)).slice(0,12) : [];
    } catch { return []; }
  }
  function saveHistory(entry) {
    const fields = ["birth","gender","calendar","leap","lon","lat","place","years"];
    const list = loadHistory().filter(x => !fields.every(k => x.req[k] === entry.req[k]));
    list.unshift(entry); localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(0, 12))); renderHistory();
  }
  function renderHistory() {
    const list = loadHistory(); $('historyCount').textContent = list.length;
    const el = $('historyList');
    $('historyClear').hidden = !list.length;
    el.innerHTML = list.length
      ? list.map((item, i) => `
          <div class="history-item">
            <div class="hi-top"><span class="hi-title">${esc(item.name || '未命名')}</span><span class="hi-gz">${esc(item.gz)}</span></div>
            <div class="hi-meta">${esc(item.req.birth)} · ${item.req.gender === 'M' ? '乾造' : '坤造'} · ${esc(item.req.place || '')}</div>
            <div class="hi-actions">
              <button type="button" class="hi-btn" data-load="${i}">观照命盘</button>
              <button type="button" class="hi-btn del" data-del="${i}">移除</button>
            </div>
          </div>`).join('')
      : '<p class="micro-hint">尚无记录。排盘后可自行选择保存。</p>';
    el.querySelectorAll('[data-load]').forEach(btn => btn.addEventListener('click', async () => {
      const it = list[parseInt(btn.dataset.load, 10)]; if (!it) return;
      await geoReady;
      if (!btn.isConnected || !$('historyDrawer').classList.contains('open')) return;
      applyReqToForm(it.req, it.name); setDrawer(false); openModal('singleModal');
    }));
    el.querySelectorAll('[data-del]').forEach(btn => btn.addEventListener('click', () => {
      if (!confirm('确认移除此条命簿记录？')) return;
      try {
        const l=loadHistory(), idx=Number(btn.dataset.del);
        if (JSON.stringify(l[idx]) !== JSON.stringify(list[idx])) { renderHistory(); return; }
        l.splice(idx,1); localStorage.setItem(HISTORY_KEY, JSON.stringify(l)); renderHistory();
      } catch { $('historyFeedback').textContent='浏览器阻止了移除，请稍后重试。'; }
    }));
    ['hpHistoryA', 'hpHistoryB'].forEach(selId => {
      const sel = $(selId); if (!sel) return;
      sel.innerHTML = '<option value="">从命簿导入…</option>' + list.map((it, i) => `<option value="${i}">${esc(it.name || '命主')} (${esc(it.gz)})</option>`).join('');
    });
  }
  function applyReqToForm(req, name) {
    $('personName').value = name || '';
    document.querySelector(`input[name=calendar][value="${req.calendar || 'solar'}"]`).checked = true;
    document.querySelector(`input[name=gender][value="${req.gender || 'M'}"]`).checked = true;
    buildTimeControls(false);
    const m = (req.birth || '').match(/^(\d{4})-(\d{2})-(\d{2})\s+(\d{2}):(\d{2})/);
    if (m) {
      $('y').value = parseInt(m[1], 10); $('mo').value = parseInt(m[2], 10); rebuildDays();
      $('d').value = parseInt(m[3], 10); $('h').value = parseInt(m[4], 10); $('mi').value = parseInt(m[5], 10);
    }
    $('leap').checked = !!req.leap;
    $('years').value = [3,5,10].includes(req.years) ? String(req.years) : '5';
    const region = GEO_FLAT.find(item => item.full === req.place);
    if (region) {
      $('prov').value = region.prov;
      fillCity(region.city, region.area);
    } else {
      $('prov').selectedIndex = -1;
      fillCity();
    }
    // 地区联动会自动填写坐标，最后恢复用户原先保存的手动修正值。
    if (req.lon != null) $('lon').value = req.lon; if (req.lat != null) $('lat').value = req.lat; $('citySearch').value = req.place || ''; $('citySearch').dataset.place = req.place || '';
  }

  /* ================= 5. 启阵仪式过场 ================= */
  let castingResolve = null;
  function runCastingRitual(promise) {
    closeAllModals(false);
    if (reduced.matches || castShown) return promise.then(result => [result]);
    castShown = true;
    const overlay = $('castingOverlay'), status = $('castingStatus'), sub = $('castingSub'), wave = $('castingShockwave');
    overlay.classList.add('active'); COSMOS_VORTEX = true; wave.classList.remove('burst');
    const stages = [
      ['星移斗转 · 校准真太阳时', '定经度时差与节气交界'],
      ['乾坤落位 · 排布四柱灵牌', '推演十神藏干与刑冲星链'],
      ['气机贯通 · 开启百年大运', '命盘已成，即将揭示'],
    ];
    let idx = 0; status.textContent = stages[0][0]; sub.textContent = stages[0][1];
    const iv = setInterval(() => {
      idx = Math.min(stages.length - 1, idx + 1);
      status.textContent = stages[idx][0]; sub.textContent = stages[idx][1];
      if (idx === 2) wave.classList.add('burst');
    }, 360);
    const minDelay = new Promise(res => { const t = setTimeout(res, 1120); castingResolve = () => { clearTimeout(t); res(); }; });
    return Promise.all([promise, minDelay]).finally(() => {
      clearInterval(iv); if (castingResolve) castingResolve(); castingResolve = null; COSMOS_VORTEX = false; overlay.classList.remove('active');
    });
  }

  function buildPlaceString() {
    const p = $('prov').value || '', c = $('city').value || '', a = $('area').value || '';
    const cn = (c === '市辖区' || c === '县' || c === '省直辖县级行政区划') ? '' : c;
    return `${p}${cn}${a}`;
  }

  async function submitSingle() {
    if (busy) return;
    showErr('formErr', '');
    if (canSend && $('citySearch').value.trim() && $('citySearch').value.trim() !== ($('citySearch').dataset.place || buildPlaceString())) { showErr('formErr','请从下拉候选中选定城市，或清空搜索后使用省市区选择器。'); return; }
    if (!canSend) { showErr('formErr', '当前未启用 HTTPS，生辰不会发送。你仍可查看示例。'); return; }
    const btn = $('submitBtn');
    let req;
    try {
      req = {
        birth: $('y').value + '-' + pad($('mo').value) + '-' + pad($('d').value) + ' ' + pad($('h').value) + ':' + pad($('mi').value),
        calendar: isLunar() ? 'lunar' : 'solar', leap: isLunar() && $('leap').checked,
        gender: document.querySelector('input[name=gender]:checked').value,
        lon: coordinate($('lon').value, 180, '经度'), lat:coordinate($('lat').value,90,'纬度'),
        place:$('citySearch').dataset.place || buildPlaceString(), years:parseInt($('years').value,10) || 5
      };
    } catch (err) { $('lon').closest('details').open = true; showErr('formErr', err.message); return; }
    busy = true; btn.disabled = true; saveEntry = null; $('v4SaveBar').hidden = true;
    try {
      const [data] = await runCastingRitual(requestChart('/api',req));
      if (data.error) { openModal('singleModal'); showErr('formErr', '未能完成推演，请检查出生日期与时辰。'); return; }
      STATE.data = data; STATE.req = req; STATE.selectedWx = null;
      const p = data.chart.pillars;
      const gz = PILLAR_KEYS.map(k => String(p[k].gan) + String(p[k].zhi)).join(' ');
      const name = $('personName').value.trim() || (req.place || '命主') + '·' + (req.gender === 'M' ? '乾' : '坤');
      saveEntry = {name,gz,req}; $('saveFeedback').textContent = '';
      renderWorkspace();
    } catch (err) { saveEntry = null; $('v4SaveBar').hidden = true; openModal('singleModal'); showErr('formErr', '推演暂未完成，请稍后重试。'); }
    finally { busy=false; btn.disabled=false; }
  }

  /* ================= 6. 渲染命盘工作台 ================= */
  function renderWorkspace() {
    enterResultsMode('single');
    $('liuzhuBanner').style.display = 'none';
    renderHero();
    renderPillarsAndArcs();
    renderWuxingTab();
    renderDaYunTab();
    renderInsightsTab();
    renderReportTab();
  }

  function renderHero() {
    const { chart, fortune, day_pillar_info } = STATE.data;
    const dm = chart.day_master, p = chart.pillars, dayGz = p.day.gan + p.day.zhi;
    $('heroSeal').textContent = dayGz;
    $('heroGrade').textContent = day_pillar_info ? `${day_pillar_info.level}日柱` : `${dm.gan}${dm.wx}本命`;
    const inp = chart.input, nameTxt = $('personName').value.trim();
    $('heroMeta').textContent = `${nameTxt ? nameTxt + ' · ' : ''}${inp.gender === 'M' ? '乾造（男）' : '坤造（女）'} · ${chart.time.solar_date}（农历 ${chart.time.lunar_date}）`;
    const img = fortune.day_master_image || { title: `${dm.gan}${dm.wx}`, desc: '' };
    $('heroTitle').textContent = img.title;
    const useStr = (fortune.yongshen?.use || []).join('、');
    $('heroSummary').textContent = `生于${dm.month_zhi}月，本命气机偏${dm.strength}（${dm.strength_level}），格局属「${chart.geju?.ge || '常规'}」；喜用神枢指向 ${useStr || '均衡'}。`;
    $('heroArchetypeDesc').textContent = img.desc;

    const badges = [];
    if (chart.geju?.ge) badges.push({ cls: '', text: `${chart.geju.ge}（${chart.geju.purity}）` });
    (chart.geju?.specials || []).forEach(s => badges.push({ cls: 'good', text: '✦ ' + s.name }));
    (fortune.pros || []).slice(0, 2).forEach(x => badges.push({ cls: 'good', text: '吉 · ' + x.title }));
    (fortune.cons || []).slice(0, 1).forEach(x => badges.push({ cls: 'warn', text: '警 · ' + x.title }));
    $('heroBadges').innerHTML = badges.map(b => `<span class="hero-badge ${b.cls}">${esc(b.text)}</span>`).join('');

    $('strengthLevelText').textContent = `${dm.strength_level}（${dm.strength}）`;
    $('strengthTrack').querySelectorAll('span').forEach(sp => sp.classList.toggle('active', sp.dataset.lv === dm.strength_level));
    const cond = dm.strength_detail?.conditions || {};
    $('condPills').innerHTML = [['得令', cond.de_ling], ['得地', cond.de_di], ['得势(印)', cond.de_yin], ['得助(比劫)', cond.de_bi]]
      .map(([k, v]) => `<span class="cond-pill ${v ? 'yes' : ''}">${v ? '✓ ' : '✗ '}${k}</span>`).join('');

    const useList = fortune.yongshen?.use || [], avoidList = fortune.yongshen?.avoid || [];
    $('ysUsePills').innerHTML = useList.filter(safeWx).map(w => `<span class="wx-pill wx-${w}" data-jump-wx="${w}">${w}</span>`).join('') || '<span class="micro-hint">—</span>';
    $('ysAvoidPills').innerHTML = avoidList.filter(safeWx).map(w => `<span class="wx-pill wx-${w}">${w}</span>`).join('') || '<span class="micro-hint">—</span>';
    $('ysUsePills').querySelectorAll('[data-jump-wx]').forEach(el => el.addEventListener('click', () => {
      STATE.selectedWx = el.dataset.jumpWx; STATE.radarMode = 'array'; activateTab('wuxing'); drawWuxingVisual();
      $('tab-wuxing').scrollIntoView({ behavior: reduced.matches ? 'auto' : 'smooth', block: 'nearest' });
    }));

    const t = chart.time;
    const parts = [
      `<span>公历钟表时间：${esc(chart.input.birth.slice(0,16))}${t.dst_applied ? ' · 已回拨夏令时 1 小时' : ''}</span>`,
      `<span>真太阳时：<strong class="gold-accent">${esc(t.true_solar)}</strong>（较标准时间 ${t.offset_min >= 0 ? '+' : ''}${esc(t.offset_min)} 分）</span>`,
      `<span>节气：${esc(t.jieqi.prev)}后 · ${esc(t.shichen)}时</span>`,
    ];
    if (t.boundary_warning) parts.push('<span class="calib-warn">⚠️ 临近节气交界（2小时内），请复核出生分钟</span>');
    if (Math.abs(t.offset_min) >= 60) parts.push(`<span class="calib-warn">⚠️ 经度时差较大（${Math.abs(t.offset_min).toFixed(0)}分钟）</span>`);
    $('timeCalibBar').innerHTML = parts.join('');
  }

  function renderPillarsAndArcs() {
    const { chart, day_pillar_info } = STATE.data;
    const pillars = chart.pillars, stemHits = chart.relations?.stem?.hits || [], branchHits = chart.relations?.branch?.hits || [];
    const allRelTags = [];
    stemHits.forEach(h => {
      const isHarm = h.type === '相冲';
      const label = isHarm ? `${h.pair.join('')}天干相冲` : `${h.pair.join('')}五合${h.status === '化' ? '化' + h.hua : ''}`;
      allRelTags.push({ isHarm, label, pillars: h.pillars, desc: `天干${label}（${h.pillars.map(k => PILLAR_INFO[k].name).join('与')}）${h.reasons?.length ? '；注：' + h.reasons.join('、') : ''}。` });
    });
    branchHits.forEach(h => {
      const isHarm = ['冲', '三刑', '自刑', '子卯刑', '害', '破'].includes(h.type);
      const label = `${h.branches.join('')}${h.type}${h.element ? '·' + h.element : ''}`;
      allRelTags.push({ isHarm, label, pillars: h.pillars, desc: `地支${label}（${h.pillars.map(k => PILLAR_INFO[k].name).join('、')}），${isHarm ? '主对应宫位有张力变动或磨合' : '主气场聚合、彼此牵引共振'}。` });
    });

    const relPillsEl = $('relSummaryPills');
    relPillsEl.innerHTML = allRelTags.length
      ? allRelTags.map((t, i) => `<button type="button" class="rel-pill ${t.isHarm ? 'harm' : 'he'}" data-rel-idx="${i}">${esc(t.label)}</button>`).join('')
      : '<span class="micro-hint">四柱气机清平，无剧烈刑冲</span>';

    const grid = $('pillarsGrid');
    grid.innerHTML = PILLAR_KEYS.map((k, idx) => {
      const p = pillars[k], info = PILLAR_INFO[k];
      return `
        <div class="pillar-slot" style="animation-delay:${idx * 0.11}s">
          <div class="pillar-card ${k === 'day' ? 'is-day' : ''}" data-pillar="${k}">
            <div class="pillar-face pillar-front">
              <div class="p-head"><span class="p-name">${info.name}</span><span>${info.stage.split(' · ')[0]}</span></div>
              <div class="p-shishen">${esc(p.shishen)}</div>
              <div class="gz-pair">
                <div class="gz-glyph wx-${safeWx(p.gan_wx)}">${esc(p.gan)}</div>
                <div class="gz-glyph wx-${safeWx(p.zhi_wx)}">${esc(p.zhi)}</div>
              </div>
              <div class="p-nayin-mini">${esc(p.nayin)} · ${esc(p.dishi)}</div>
              <div class="flip-hint">点击翻转观藏干 ↻</div>
            </div>
            <div class="pillar-face pillar-back">
              <div class="p-head"><span class="p-name">${info.name} · 秘藏</span><span>${esc(p.gan)}${esc(p.zhi)}</span></div>
              <div class="p-meta-list">
                <div class="p-meta-row"><span class="p-meta-k">天干五行</span><span class="p-meta-v">${esc(p.gan_yy)}${safeWx(p.gan_wx)}（${esc(p.shishen)}）</span></div>
                <div class="p-meta-row"><span class="p-meta-k">地支五行</span><span class="p-meta-v">${esc(p.zhi_yy)}${safeWx(p.zhi_wx)}</span></div>
                <div class="p-meta-row"><span class="p-meta-k">地支藏干</span><span class="p-meta-v">${esc(p.canggan.join(' · '))}</span></div>
                <div class="p-meta-row"><span class="p-meta-k">藏干十神</span><span class="p-meta-v">${esc(p.canggan_shishen.join(' · '))}</span></div>
                <div class="p-meta-row"><span class="p-meta-k">纳音 / 旬空</span><span class="p-meta-v">${esc(p.nayin)} / ${esc(p.xunkong)}</span></div>
              </div>
              <div class="flip-hint">再次点击翻回正面 ↺</div>
            </div>
          </div>
        </div>`;
    }).join('');

    const colX = { year: 100, month: 300, day: 500, hour: 700 };
    $('stemArcsSvg').innerHTML = stemHits.slice(0, 4).map((h, i) => {
      const x1 = colX[h.pillars[0]], x2 = colX[h.pillars[1]], mx = (x1 + x2) / 2;
      const archY = Math.max(10, 48 - i * 11 - Math.abs(x2 - x1) * 0.04);
      const color = h.type === '相冲' ? '#ff6b57' : '#4cd9a0';
      const label = h.type === '相冲' ? `${h.pair.join('')}冲` : `${h.pair.join('')}合`;
      const d = `M ${x1} 58 Q ${mx} ${archY} ${x2} 58`;
      return `<g class="arc-group" data-pillars="${h.pillars.filter(k => PILLAR_KEYS.includes(k)).join(',')}"><path d="${d}" class="arc-path" stroke="${color}" opacity="0.6"/><path d="${d}" class="arc-pulse" stroke="${color}"/><rect x="${mx - 23}" y="${(archY + 58) / 2 - 14}" width="46" height="19" rx="9.5" class="arc-label-bg" stroke="${color}"/><text x="${mx}" y="${(archY + 58) / 2 - 4.5}" class="arc-label-txt" fill="${color}">${esc(label)}</text></g>`;
    }).join('');

    $('branchArcsSvg').innerHTML = branchHits.slice(0, 6).map((h, i) => {
      const xs = h.pillars.map(k => colX[k]).sort((a, b) => a - b);
      const x1 = xs[0], x2 = xs[xs.length - 1], mx = (x1 + x2) / 2;
      const depth = Math.min(82, 30 + i * 11 + (x2 - x1) * 0.05);
      const isHarm = ['冲', '三刑', '自刑', '子卯刑', '害', '破'].includes(h.type);
      const color = isHarm ? '#ff6b57' : '#dfb464';
      const label = `${h.branches.join('')}${h.type}`, lw = Math.max(48, label.length * 12 + 14);
      const d = `M ${x1} 4 Q ${mx} ${depth} ${x2} 4`;
      return `<g class="arc-group" data-pillars="${h.pillars.filter(k => PILLAR_KEYS.includes(k)).join(',')}"><path d="${d}" class="arc-path" stroke="${color}" opacity="0.58"/><path d="${d}" class="arc-pulse" stroke="${color}"/><rect x="${mx - lw / 2}" y="${depth * 0.56 - 9}" width="${lw}" height="19" rx="9.5" class="arc-label-bg" stroke="${color}"/><text x="${mx}" y="${depth * 0.56 + 0.5}" class="arc-label-txt" fill="${color}">${esc(label)}</text></g>`;
    }).join('');

    const highlightPillars = (pList, text) => {
      grid.querySelectorAll('.pillar-card').forEach(c => c.classList.toggle('highlight', pList.includes(c.dataset.pillar)));
      document.querySelectorAll('.arc-group').forEach(g => {
        const gp = g.dataset.pillars.split(',');
        const hit = pList.length > 0 && (pList.every(x => gp.includes(x)) || (pList.length === 1 && gp.includes(pList[0])));
        g.classList.toggle('hot', hit); g.classList.toggle('dim', pList.length > 0 && !hit);
      });
      if (text) $('inspectorText').textContent = text;
    };

    grid.querySelectorAll('.pillar-card').forEach(card => {
      const k = card.dataset.pillar, info = PILLAR_INFO[k], pk = pillars[k];
      card.addEventListener('click', () => {
        card.classList.toggle('flipped');
        highlightPillars([k], `${info.name}（${pk.gan}${pk.zhi} · ${info.stage}）：${info.desc} 地支藏干为「${pk.canggan.join('、')}」（${pk.canggan_shishen.join('、')}）。`);
      });
    });

    relPillsEl.querySelectorAll('.rel-pill').forEach(btn => {
      const item = allRelTags[parseInt(btn.dataset.relIdx, 10)];
      const fire = () => {
        relPillsEl.querySelectorAll('.rel-pill').forEach(b => b.classList.remove('active'));
        btn.classList.add('active'); highlightPillars(item.pillars, item.desc);
      };
      btn.addEventListener('click', fire); btn.addEventListener('mouseenter', fire);
    });

    const ex = chart.extra || {};
    $('pillarExtras').innerHTML = `
      <div class="extra-box">
        <h4>日柱断要 · ${esc(pillars.day.gan + pillars.day.zhi)}${day_pillar_info ? `（${esc(day_pillar_info.level)}）` : ''}</h4>
        <p style="margin:0">${esc(day_pillar_info?.brief || '日柱定本命根基，须合全局旺衰与其余三柱同参。')}</p>
      </div>
      <div class="extra-box">
        <h4>先天宫位</h4>
        <p style="margin:0"><strong class="gold-accent">胎元</strong> ${esc(ex.taiyuan)}（${esc(ex.taiyuan_nayin)}） · <strong class="gold-accent">命宫</strong> ${esc(ex.minggong)}（${esc(ex.minggong_nayin)}）<br><strong class="gold-accent">身宫</strong> ${esc(ex.shengong)}（${esc(ex.shengong_nayin)}） · <strong class="gold-accent">胎息</strong> ${esc(ex.taixi)}</p>
      </div>`;
  }

  function renderWuxingTab() {
    const { chart, fortune } = STATE.data;
    const wx = chart.facts?.wuxing || {}, pct = wx.pct || {};
    drawWuxingVisual();
    $('wxBars').innerHTML = WX_ORDER.map(w => `
      <div class="wx-bar-row">
        <strong style="color:${WX_COLORS[w]}">${w}</strong>
        <div class="wx-bar-track"><div class="wx-bar-fill" data-pct="${safeNum(pct[w])}" style="background:${WX_COLORS[w]};color:${WX_COLORS[w]}"></div></div>
        <span style="text-align:right;font-variant-numeric:tabular-nums;color:var(--ink-2)">${safeNum(pct[w]).toFixed(1)}%</span>
      </div>`).join('');
    requestAnimationFrame(() => $('wxBars').querySelectorAll('.wx-bar-fill').forEach(el => { el.style.width = `${Math.min(100, parseFloat(el.dataset.pct) * 1.45)}%`; }));
    $('wxNotesList').innerHTML = (wx.notes || []).map(n => `<li>${esc(n)}</li>`).join('');
    const guides = fortune.wx_guides || [];
    $('wxGuideCards').innerHTML = guides.map(g => `
      <div class="guide-card">
        <div class="guide-card-head"><span class="wx-pill wx-${safeWx(g.wx)}">宜 · 补${safeWx(g.wx)}</span></div>
        <p><strong>开运色系：</strong>${esc(g.color)}</p><p><strong>有利方位：</strong>${esc(g.direction)}</p>
        <p><strong>适配行业：</strong>${esc(g.careers)}</p><p><strong>日常调候：</strong>${esc(g.habit)}</p>
      </div>`).join('') || '<p class="micro-hint">五行气机均衡，顺势修心即可。</p>';
  }

  function drawWuxingVisual() {
    const svg = $('radarSvg'), { chart, fortune } = STATE.data;
    const cx = 180, cy = 170, R = 114;
    if (STATE.radarMode === 'dims') {
      const dims = fortune.five_dims || [];
      const pt = (i, r) => { const a = (i * 72 - 90) * Math.PI / 180; return [cx + Math.cos(a) * R * r, cy + Math.sin(a) * R * r]; };
      const rings = [0.25, 0.5, 0.75, 1].map(r => `<polygon points="${dims.map((_, i) => pt(i, r).map(n => n.toFixed(1)).join(',')).join(' ')}" fill="none" stroke="rgba(223,180,100,0.2)"/>`).join('');
      const spokes = dims.map((_, i) => { const [x, y] = pt(i, 1); return `<line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="rgba(223,180,100,0.18)"/>`; }).join('');
      const poly = dims.map((d, i) => pt(i, d.score / 100).map(n => n.toFixed(1)).join(',')).join(' ');
      const nodes = dims.map((d, i) => {
        const [x, y] = pt(i, d.score / 100), [lx, ly] = pt(i, 1.22);
        return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="5" fill="#fae3a8" stroke="#e04f3e" stroke-width="2"/><text x="${lx.toFixed(1)}" y="${(ly - 2).toFixed(1)}" text-anchor="middle" font-size="13" font-weight="700" fill="#fae3a8">${esc(d.name)}</text><text x="${lx.toFixed(1)}" y="${(ly + 14).toFixed(1)}" text-anchor="middle" font-size="11.5" fill="#867d6e">${esc(d.score)}</text>`;
      }).join('');
      svg.innerHTML = `${rings}${spokes}<polygon points="${poly}" fill="rgba(223,180,100,0.22)" stroke="#dfb464" stroke-width="2.2"/>${nodes}`;
      $('arrayInspector').textContent = '五维命格星图：综合格局纯度、十神组合与五行平衡度生成';
      return;
    }

    const pct = chart.facts?.wuxing?.pct || {}, useSet = new Set(fortune.yongshen?.use || []), pos = {};
    WX_ORDER.forEach((w, i) => { const a = (i * 72 - 90) * Math.PI / 180; pos[w] = { x: cx + Math.cos(a) * R, y: cy + Math.sin(a) * R }; });
    const sel = STATE.selectedWx;
    const shengLines = WX_ORDER.map(w => {
      const nxt = WX_SHENG[w], p1 = pos[w], p2 = pos[nxt], hot = sel && (sel === w || sel === nxt);
      return `<line x1="${p1.x.toFixed(1)}" y1="${p1.y.toFixed(1)}" x2="${p2.x.toFixed(1)}" y2="${p2.y.toFixed(1)}" stroke="${hot ? '#4cd9a0' : 'rgba(223,180,100,0.38)'}" stroke-width="${hot ? 2.8 : 1.5}" class="sheng-arc"/>`;
    }).join('');
    const keLines = WX_ORDER.map(w => {
      const tgt = WX_KE[w], p1 = pos[w], p2 = pos[tgt], hot = sel && (sel === w || sel === tgt);
      return `<line x1="${p1.x.toFixed(1)}" y1="${p1.y.toFixed(1)}" x2="${p2.x.toFixed(1)}" y2="${p2.y.toFixed(1)}" stroke="${hot ? '#ff6b57' : 'rgba(255,107,87,0.16)'}" stroke-width="${hot ? 2.2 : 1}" stroke-dasharray="4 4"/>`;
    }).join('');
    const orbs = WX_ORDER.map(w => {
      const p = pos[w], v = pct[w] || 0, rad = 18 + Math.min(18, v * 0.42), col = WX_COLORS[w], isUse = useSet.has(w), isSel = sel === w;
      return `<g class="wx-orb-node" data-wx="${w}">
        <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${(rad + (isSel ? 9 : 5)).toFixed(1)}" fill="${col}" opacity="${isSel ? 0.28 : 0.13}"/>
        <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${rad.toFixed(1)}" fill="#121420" stroke="${col}" stroke-width="${isSel ? 3.2 : (isUse ? 2.4 : 1.6)}"/>
        <text x="${p.x.toFixed(1)}" y="${(p.y - 1).toFixed(1)}" text-anchor="middle" font-family="serif" font-size="18" font-weight="700" fill="${col}">${w}</text>
        <text x="${p.x.toFixed(1)}" y="${(p.y + 14).toFixed(1)}" text-anchor="middle" font-size="10.5" fill="#c5baa4">${v.toFixed(0)}%</text>
        ${isUse ? `<text x="${p.x.toFixed(1)}" y="${(p.y - rad - 6).toFixed(1)}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#fae3a8">★喜用</text>` : ''}
      </g>`;
    }).join('');
    svg.innerHTML = `<circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="rgba(223,180,100,0.16)" stroke-dasharray="3 5"/><circle cx="${cx}" cy="${cy}" r="30" fill="rgba(223,180,100,0.08)" stroke="rgba(223,180,100,0.35)"/><text x="${cx}" y="${cy + 6}" text-anchor="middle" font-family="serif" font-size="16" fill="#dfb464">生克</text>${keLines}${shengLines}${orbs}`;
    svg.querySelectorAll('.wx-orb-node').forEach(node => node.addEventListener('click', () => { STATE.selectedWx = node.dataset.wx; drawWuxingVisual(); }));
    if (sel) {
      const v = (pct[sel] || 0).toFixed(1), role = useSet.has(sel) ? '【喜用五行 · 宜多补益】' : '【忌偏重 · 宜流通转化】', parent = WX_ORDER.find(k => WX_SHENG[k] === sel);
      $('arrayInspector').textContent = `${sel}行（占比 ${v}%）${role}：${parent}生${sel}，${sel}生${WX_SHENG[sel]}，${sel}克${WX_KE[sel]}。`;
    } else $('arrayInspector').textContent = '点击任意五行灵珠，点亮其相生相克能量流向';
  }

  function renderDaYunTab() {
    const { fortune, dayun_detail } = STATE.data, nowYear = new Date().getFullYear();
    $('trendBox').innerHTML = (fortune.trend || []).map(t => `<p>✦ ${esc(t)}</p>`).join('') +
      (fortune.advice || []).map(a => `<p>❖ <strong class="gold-accent">行运建议：</strong>${esc(a)}</p>`).join('');
    const list = (dayun_detail || []).slice(0, 9); if (!list.length) return;
    let curIdx = list.findIndex(d => nowYear >= d.start_year && nowYear <= d.end_year);
    if (curIdx < 0) curIdx = Math.min(2, list.length - 1);
    const scrubber = $('dayunScrubber'); scrubber.max = String(list.length - 1); scrubber.value = String(curIdx);

    const svg = $('dayunCurveSvg'), W = 860, H = 220, padX = 56, padY = 36;
    const stepX = list.length > 1 ? (W - padX * 2) / (list.length - 1) : 0;
    const scoreToY = s => H / 2 - s * 58;
    const coords = list.map((d, i) => ({ x: padX + i * stepX, y: scoreToY(d.score), d, i }));
    const lineD = coords.map((p, i) => i === 0 ? `M ${p.x} ${p.y}` : `C ${(coords[i - 1].x + p.x) / 2} ${coords[i - 1].y}, ${(coords[i - 1].x + p.x) / 2} ${p.y}, ${p.x} ${p.y}`).join(' ');
    const areaD = `${lineD} L ${coords[coords.length - 1].x} ${H - padY} L ${coords[0].x} ${H - padY} Z`;
    const colorOf = s => s >= 0.2 ? '#4cd9a0' : (s <= -0.2 ? '#ff6b57' : '#dfb464');
    svg.innerHTML = `<defs><linearGradient id="dyStarGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#dfb464" stop-opacity="0.34"/><stop offset="100%" stop-color="#dfb464" stop-opacity="0"/></linearGradient></defs>
      <line x1="${padX - 16}" y1="${H / 2}" x2="${W - padX + 16}" y2="${H / 2}" stroke="rgba(223,180,100,0.22)" stroke-dasharray="4 5"/>
      <text x="16" y="${H / 2 + 4}" font-size="11" fill="#867d6e">平</text><text x="16" y="${scoreToY(0.9)}" font-size="11" fill="#4cd9a0">顺</text><text x="16" y="${scoreToY(-0.9)}" font-size="11" fill="#ff6b57">滞</text>
      <path d="${areaD}" fill="url(#dyStarGrad)"/><path d="${lineD}" fill="none" stroke="#dfb464" stroke-width="2.6" stroke-linecap="round"/>
      ${coords.map(p => `<g class="dy-node" data-idx="${p.i}" style="cursor:pointer"><circle cx="${p.x}" cy="${p.y}" r="${p.i === curIdx ? 12 : 8}" fill="${colorOf(p.d.score)}" opacity="0.22"/><circle class="dy-core" cx="${p.x}" cy="${p.y}" r="${p.i === curIdx ? 7.5 : 5}" fill="${colorOf(p.d.score)}" stroke="#0e1019" stroke-width="2"/><text x="${p.x}" y="${p.y - 15}" text-anchor="middle" font-size="13.5" font-weight="700" font-family="serif" fill="#fae3a8">${esc(p.d.ganzhi)}</text><text x="${p.x}" y="${H - 12}" text-anchor="middle" font-size="11" fill="#867d6e">${Math.round(p.d.start_age)}岁</text></g>`).join('')}`;

    const row = $('dayunCardsRow');
    row.innerHTML = list.map((d, i) => {
      const isNow = nowYear >= d.start_year && nowYear <= d.end_year;
      const cls = d.score >= 0.2 ? 'color:var(--good)' : (d.score <= -0.2 ? 'color:var(--bad)' : 'color:var(--gold)');
      return `<button type="button" class="dy-chip ${i === curIdx ? 'active' : ''} ${isNow ? 'current' : ''}" data-idx="${i}"><div class="dy-gz">${esc(d.ganzhi)}</div><div class="dy-age">${Math.round(d.start_age)}–${Math.round(d.end_age)}岁</div><div class="dy-tag" style="${cls}">${esc(d.shishen || '')} · ${esc(d.label)}</div></button>`;
    }).join('');

    const selectDaYun = idx => {
      STATE.selectedDaYunIdx = idx; scrubber.value = String(idx);
      const dy = list[idx]; $('scrubCurrentLabel').textContent = `${dy.ganzhi}（${Math.round(dy.start_age)}–${Math.round(dy.end_age)}岁）`;
      row.querySelectorAll('.dy-chip').forEach((c, i) => c.classList.toggle('active', i === idx));
      svg.querySelectorAll('.dy-core').forEach((c, i) => c.setAttribute('r', i === idx ? '8' : '5'));
      renderLiuNianForDaYun(dy);
    };
    row.querySelectorAll('.dy-chip').forEach(btn => btn.addEventListener('click', () => selectDaYun(parseInt(btn.dataset.idx, 10))));
    svg.querySelectorAll('.dy-node').forEach(g => g.addEventListener('click', () => selectDaYun(parseInt(g.dataset.idx, 10))));
    scrubber.oninput = () => selectDaYun(parseInt(scrubber.value, 10));
    selectDaYun(curIdx);
  }

  function renderLiuNianForDaYun(dy) {
    if (!dy) return;
    const nowYear = new Date().getFullYear();
    $('drillTitle').textContent = `${dy.ganzhi}大运（${dy.start_year}–${dy.end_year} · ${Math.round(dy.start_age)}–${Math.round(dy.end_age)}岁 · ${dy.shishen} · ${dy.label}）`;
    const grid = $('liunianGrid'), years = dy.years || [], defaultYr = years.find(y => y.year === nowYear) || years[0];
    grid.innerHTML = years.map((y, i) => {
      const bCls = y.score >= 0.2 ? 'good' : (y.score <= -0.2 ? 'bad' : 'mid');
      const trig = y.events?.length ? `${y.events[0].pillar_cn}${y.events[0].type}` : '平稳';
      return `<div class="ln-card ${y.year === nowYear ? 'is-now' : ''} ${y === defaultYr ? 'active' : ''}" data-yidx="${i}"><div class="ln-top"><span class="ln-yr">${esc(y.year)}年</span><span class="ln-gz" style="color:${WX_COLORS[y.gan_wx] || '#fae3a8'}">${esc(y.ganzhi)}</span></div><div class="ln-sub"><span>${esc(y.age)}岁 · ${esc(y.shishen)}</span><span class="ln-badge ${bCls}">${esc(y.label)}</span></div><div class="ln-sub" style="margin-top:4px;font-size:11px">引动：${esc(trig)}</div></div>`;
    }).join('');
    const showYear = y => {
      const hitPillars = (y.events || []).map(e => e.pillar);
      $('pillarsGrid').querySelectorAll('.pillar-card').forEach(c => c.classList.toggle('trigger-hit', hitPillars.includes(c.dataset.pillar)));
      const banner = $('liuzhuBanner'); banner.style.display = 'flex';
      banner.innerHTML = `<span>✦ <strong>六柱同参感应中：</strong>大运 <strong class="gold-accent">${esc(dy.ganzhi)}</strong> × 流年 <strong class="gold-accent">${esc(y.year)} ${esc(y.ganzhi)}</strong>（${esc(y.age)}岁 · ${esc(y.shishen)}）</span><span>${hitPillars.length ? '引动原局：' + esc(y.events.map(e => `${e.pillar_cn}柱${e.type}`).join('、')) : '与原局平和共振'}</span>`;
      const pills = [...(y.events || []).map(e => `<span class="spot-pill ${e.type === '合' ? 'he' : ''}">引动${esc(e.pillar_cn)}柱（${esc(e.type)} ${esc(e.with)}）</span>`), ...(y.dayun_events || []).map(de => `<span class="spot-pill">${esc(de)}</span>`)].join('');
      const noteItems = (y.notes || []).map(n => `<li>${esc(n)}</li>`).join('');
      $('liunianSpotlight').innerHTML = `<div class="spot-title"><span>${esc(y.year)} 年（${esc(y.age)} 岁）· ${esc(y.ganzhi)} · 流年${esc(y.shishen)}</span><span class="ln-badge ${y.score >= 0.2 ? 'good' : (y.score <= -0.2 ? 'bad' : 'mid')}">运势：${esc(y.label)}</span></div><p style="margin:4px 0"><strong class="gold-accent">年度气机主线：</strong>${esc(y.base_note)}</p>${pills ? `<div class="spot-events">${pills}</div>` : '<p class="micro-hint">该年与原局无剧烈刑冲，顺流年十神主线稳步推进。</p>'}${noteItems ? `<ul class="clean-list" style="margin-top:6px">${noteItems}</ul>` : ''}`;
    };
    grid.querySelectorAll('.ln-card').forEach(card => card.addEventListener('click', () => {
      grid.querySelectorAll('.ln-card').forEach(c => c.classList.remove('active'));
      card.classList.add('active'); showYear(years[parseInt(card.dataset.yidx, 10)]);
    }));
    if (defaultYr) showYear(defaultYr);
  }

  function renderInsightsTab() {
    const { chart, claims, shensha_notes } = STATE.data, allItems = (claims?.claims || []).filter(c => c.category !== '用神');
    const draw = () => {
      const pol = STATE.polarityFilter, filtered = pol === 'all' ? allItems : allItems.filter(x => String(x.polarity) === pol);
      $('insightsGrid').innerHTML = filtered.length
        ? filtered.map(h => `<div class="insight-card pol-${[-1,0,1].includes(h.polarity) ? h.polarity : 0}"><div class="ic-head"><span class="ic-title">${esc(h.title || h.name)}</span><div class="ic-meta"><span class="ic-cat">${esc(h.category || '综合')}</span>${h.level === 'C' ? '<span class="ic-ref">参考</span>' : ''}</div></div><p class="ic-plain">${esc(h.plain || h.claim)}</p></div>`).join('')
        : '<p class="micro-hint">当前筛选暂无对应灵签。</p>';
    };
    $('polarityFilter').querySelectorAll('.filter-chip').forEach(btn => {
      btn.onclick = () => { STATE.polarityFilter = btn.dataset.pol; $('polarityFilter').querySelectorAll('.filter-chip').forEach(b => b.classList.toggle('active', b === btn)); draw(); };
    });
    draw();

    const seen = new Set(), ssList = []; (chart.shensha || []).forEach(s => { if (!seen.has(s.name)) { seen.add(s.name); ssList.push(s); } });
    const strip = $('shenshaStrip'), detail = $('shenshaDetail'); detail.style.display = 'none';
    strip.innerHTML = ssList.length ? ssList.map((s, i) => `<button type="button" class="ss-pill" data-sidx="${i}">✦ ${esc(s.name)}（${esc(s.zhi)}）</button>`).join('') : '<span class="micro-hint">未检出常用特殊神煞。</span>';
    strip.querySelectorAll('.ss-pill').forEach(btn => btn.addEventListener('click', () => {
      strip.querySelectorAll('.ss-pill').forEach(b => b.classList.remove('active')); btn.classList.add('active');
      const s = ssList[parseInt(btn.dataset.sidx, 10)], note = shensha_notes?.[s.name] || '传统文化辅助神煞，合全局喜用参考即可。';
      detail.innerHTML = `<strong class="gold-accent">${esc(s.name)}（落 ${esc(s.zhi)} 支${s.note ? ' · ' + esc(s.note) : ''}）：</strong>${esc(note)}`; detail.style.display = 'block';
    }));
  }

  function renderReportTab() {
    const template = document.createElement('template');
    template.innerHTML = STATE.data.html || '';
    const sheet = template.content.querySelector('.sheet');
    const output = $('reportRendered');
    output.replaceChildren();
    if (!sheet) { output.textContent = '命书生成失败'; return; }
    const allowed = new Set('H1 H2 H3 H4 H5 H6 P UL OL LI TABLE THEAD TBODY TR TH TD STRONG B EM I SPAN DIV SECTION ARTICLE HEADER FOOTER BR HR BLOCKQUOTE CODE PRE DETAILS SUMMARY'.split(' '));
    const discard = new Set('SCRIPT STYLE IFRAME OBJECT EMBED LINK META IMG SVG MATH TEMPLATE FORM INPUT BUTTON AUDIO VIDEO NOSCRIPT'.split(' '));
    const clean = (from,to) => {
      for (const child of from.childNodes) {
        if (child.nodeType === 3) { to.append(document.createTextNode(child.nodeValue)); continue; }
        if (child.nodeType !== 1 || discard.has(child.tagName)) continue;
        if (!allowed.has(child.tagName)) { clean(child,to); continue; }
        const el = document.createElement(child.tagName); clean(child,el); to.append(el);
      }
    };
    clean(sheet,output);
  }

  /* ================= 7. 双人合盘 ================= */
  async function submitHepan(e) {
    e.preventDefault(); if (busy) return; showErr('hepanErr','');
    if (!canSend) { showErr('hepanErr','当前未启用 HTTPS，生辰不会发送。你仍可查看示例。'); return; }
    const btn = $('hepanSubmitBtn');
    let body;
    const labels = {name_a:$('hpNameA').value.trim() || '甲方',name_b:$('hpNameB').value.trim() || '乙方'};
    const person = s => {
      const raw = $('hpBirth'+s).value;
      if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(raw)) throw new Error('请填写两人的完整出生日期与时间。');
      return {birth:raw.replace('T',' '),gender:document.querySelector('input[name=hpGender'+s+']:checked').value,
        lon:coordinate($('hpLon'+s).value,180,'经度')};
    };
    try { body={name_a:'甲方',name_b:'乙方',a:person('A'),b:person('B')}; }
    catch (err) { showErr('hepanErr',err.message); return; }
    busy=true; btn.disabled=true;
    try {
      const [res] = await runCastingRitual(requestChart('/api/hepan',body));
      if (res.error) { openModal('hepanModal'); showErr('hepanErr','未能完成合盘，请检查双方的出生资料。'); return; }
      const named = text => String(text ?? '').replace(/甲方|乙方/g, k => k === '甲方' ? labels.name_a : labels.name_b);
      renderHepanResult({...res,...labels,summary:named(res.summary),
        dimensions:res.dimensions.map(x => ({...x,detail:named(x.detail)})),
        advice:res.advice.map(named)});
    } catch (err) { openModal('hepanModal'); showErr('hepanErr','合盘暂未完成，请稍后重试。'); }
    finally { busy=false; btn.disabled=false; }
  }

  function renderHepanResult(r) {
    r = {...r, score: Math.min(100,Math.max(0,safeNum(r.score)))};
    enterResultsMode('hepan');
    const box = $('hepanResult'), circ = 2 * Math.PI * 58, targetOffset = circ * (1 - r.score / 100);
    box.innerHTML = `
      <div class="hepan-score-hero">
        <div class="score-ring-wrap">
          <svg viewBox="0 0 146 146" width="146" height="146">
            <defs><linearGradient id="eclipseGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#fae3a8"/><stop offset="55%" stop-color="#dfb464"/><stop offset="100%" stop-color="#e04f3e"/></linearGradient></defs>
            <circle cx="73" cy="73" r="58" fill="none" stroke="rgba(223,180,100,0.16)" stroke-width="10"/>
            <circle id="hpRingArc" cx="73" cy="73" r="58" fill="none" stroke="url(#eclipseGrad)" stroke-width="10" stroke-linecap="round" stroke-dasharray="${circ.toFixed(1)}" stroke-dashoffset="${circ.toFixed(1)}" transform="rotate(-90 73 73)" style="transition:stroke-dashoffset 1.1s cubic-bezier(0.22,1,0.36,1)"/>
          </svg>
          <div class="score-ring-num"><strong id="hpScoreNum">0</strong><span>${esc(r.grade)}</span></div>
        </div>
        <div style="flex:1;min-width:240px">
          <div class="hero-eyebrow">${esc(r.name_a)}（${esc(r.dm_a.gz)} · ${esc(r.dm_a.wx)}） × ${esc(r.name_b)}（${esc(r.dm_b.gz)} · ${esc(r.dm_b.wx)}）</div>
          <h3 class="gold-text" style="margin:4px 0 8px;font-family:var(--font-serif);font-size:23px">合盘契合 · ${esc(r.grade)}</h3>
          <p style="margin:0;color:var(--ink-2);font-size:14.5px">${esc(r.summary)}</p>
          <div style="margin-top:12px;display:flex;gap:8px;flex-wrap:wrap">
            <button type="button" class="btn-gold-ghost" id="btnReHepan">重新合盘</button>
            <button type="button" class="btn-ghost" id="btnHepanBack">返回天机罗盘</button>
          </div>
        </div>
      </div>
      <div class="hepan-dims">${r.dimensions.map(d => `<div class="hp-dim-card"><div class="hp-dim-top"><span>${esc(d.name)}</span><span class="gold-accent">${esc(d.score)} / ${esc(d.max)}</span></div><div class="hp-dim-tag">${esc(d.tag)}</div><p class="hp-dim-detail">${esc(d.detail)}</p></div>`).join('')}</div>
      <div style="margin-top:18px;padding-top:14px;border-top:1px dashed var(--line-strong)"><h4 class="gold-accent" style="margin:0 0 8px;font-family:var(--font-serif)">相处之道</h4><ul class="clean-list">${r.advice.map(a => `<li>${esc(a)}</li>`).join('')}</ul></div>`;

    $('btnReHepan').addEventListener('click', () => openModal('hepanModal'));
    $('btnHepanBack').addEventListener('click', showCompassStage);
    requestAnimationFrame(() => {
      const arc = $('hpRingArc'); if (arc) arc.setAttribute('stroke-dashoffset', targetOffset.toFixed(1));
      if (reduced.matches) { $('hpScoreNum').textContent = String(r.score); return; }
      let cur = 0; const numEl = $('hpScoreNum');
      const step = () => { cur = Math.min(r.score, cur + Math.ceil((r.score - cur) / 8)); if (numEl) numEl.textContent = String(cur); if (cur < r.score) requestAnimationFrame(step); };
      requestAnimationFrame(step);
    });
  }

  /* ================= 8. 黑金海报 PNG ================= */
  function exportPosterPng() {
    if (!STATE.data) return;
    const { chart, fortune } = STATE.data, canvas = $('posterCanvas'), ctx = canvas.getContext('2d'), W = canvas.width, H = canvas.height;
    const bg = ctx.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, '#131624'); bg.addColorStop(0.5, '#090b12'); bg.addColorStop(1, '#12101a');
    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = 'rgba(223,180,100,0.45)'; ctx.lineWidth = 2; ctx.strokeRect(32, 32, W - 64, H - 64);
    ctx.strokeStyle = 'rgba(223,180,100,0.18)'; ctx.lineWidth = 1; ctx.strokeRect(42, 42, W - 84, H - 84);
    for (let i = 0; i < 65; i++) { ctx.fillStyle = `rgba(250,227,168,${(Math.random() * 0.45 + 0.1).toFixed(2)})`; ctx.beginPath(); ctx.arc(50 + Math.random() * (W - 100), 50 + Math.random() * (H - 100), Math.random() * 1.8 + 0.5, 0, Math.PI * 2); ctx.fill(); }
    ctx.fillStyle = '#b83225'; ctx.fillRect(72, 74, 56, 56); ctx.strokeStyle = '#fae3a8'; ctx.strokeRect(72, 74, 56, 56);
    ctx.fillStyle = '#fff6db'; ctx.font = 'bold 22px serif'; ctx.textAlign = 'center'; ctx.fillText('太虚', 100, 110);
    ctx.textAlign = 'left'; ctx.fillStyle = '#fae3a8'; ctx.font = 'bold 34px serif'; ctx.fillText('太虚观象 · 本命星图', 148, 108);
    ctx.fillStyle = '#867d6e'; ctx.font = '18px sans-serif'; ctx.fillText(`${chart.time.solar_date} · ${chart.input.gender === 'M' ? '乾造' : '坤造'} · 真太阳时 ${chart.time.true_solar}`, 148, 138);
    const dm = chart.day_master, img = fortune.day_master_image || { title: dm.gan + dm.wx, desc: '' };
    ctx.fillStyle = 'rgba(223,180,100,0.08)'; ctx.fillRect(72, 174, W - 144, 150); ctx.strokeStyle = 'rgba(223,180,100,0.35)'; ctx.strokeRect(72, 174, W - 144, 150);
    ctx.fillStyle = '#fae3a8'; ctx.font = 'bold 30px serif'; ctx.fillText(img.title, 100, 224);
    ctx.fillStyle = '#f3ead8'; ctx.font = '20px sans-serif'; ctx.fillText(`旺衰：${dm.strength_level}    格局：${chart.geju?.ge || '常规'}    喜用：${(fortune.yongshen?.use || []).join('、') || '均衡'}`, 100, 266);
    ctx.fillStyle = '#c5baa4'; ctx.font = '18px sans-serif'; ctx.fillText((img.desc || '').slice(0, 38), 100, 302);
    const p = chart.pillars, cardW = 176, gap = 17, startX = 72, cardY = 358;
    PILLAR_KEYS.forEach((k, i) => {
      const x = startX + i * (cardW + gap), pk = p[k];
      ctx.fillStyle = k === 'day' ? 'rgba(184,50,37,0.22)' : 'rgba(255,255,255,0.04)'; ctx.fillRect(x, cardY, cardW, 256);
      ctx.strokeStyle = k === 'day' ? '#dfb464' : 'rgba(223,180,100,0.3)'; ctx.strokeRect(x, cardY, cardW, 256);
      ctx.textAlign = 'center'; ctx.fillStyle = '#867d6e'; ctx.font = '18px serif'; ctx.fillText(PILLAR_INFO[k].name, x + cardW / 2, cardY + 36);
      ctx.fillStyle = k === 'day' ? '#ff9d8f' : '#dfb464'; ctx.font = 'bold 17px sans-serif'; ctx.fillText(pk.shishen, x + cardW / 2, cardY + 66);
      ctx.fillStyle = WX_COLORS[pk.gan_wx] || '#fff'; ctx.font = 'bold 54px serif'; ctx.fillText(pk.gan, x + cardW / 2, cardY + 134);
      ctx.fillStyle = WX_COLORS[pk.zhi_wx] || '#fff'; ctx.fillText(pk.zhi, x + cardW / 2, cardY + 200);
      ctx.fillStyle = '#c5baa4'; ctx.font = '16px sans-serif'; ctx.fillText(pk.nayin || '', x + cardW / 2, cardY + 236);
    });
    ctx.textAlign = 'left'; ctx.fillStyle = '#fae3a8'; ctx.font = 'bold 24px serif'; ctx.fillText('五行气机能量', 72, 668);
    const pct = chart.facts?.wuxing?.pct || {};
    WX_ORDER.forEach((w, i) => {
      const y = 708 + i * 44, v = pct[w] || 0;
      ctx.fillStyle = WX_COLORS[w]; ctx.font = 'bold 20px serif'; ctx.fillText(w, 72, y + 18);
      ctx.fillStyle = 'rgba(255,255,255,0.08)'; ctx.fillRect(114, y + 2, 620, 18);
      ctx.fillStyle = WX_COLORS[w]; ctx.fillRect(114, y + 2, Math.min(620, 620 * (v / 65)), 18);
      ctx.fillStyle = '#c5baa4'; ctx.font = '18px sans-serif'; ctx.fillText(`${v.toFixed(1)}%`, 750, y + 18);
    });
    ctx.fillStyle = '#fae3a8'; ctx.font = 'bold 24px serif'; ctx.fillText('大运趋势与行运建议', 72, 976);
    let cy = 1020; ctx.fillStyle = '#c5baa4'; ctx.font = '19px sans-serif';
    [...(fortune.trend || []).slice(0, 2), ...(fortune.advice || []).slice(0, 2)].forEach(line => {
      (line.match(/.{1,36}/g) || []).forEach((ch, idx) => { ctx.fillText((idx === 0 ? '✦ ' : '  ') + ch, 72, cy); cy += 32; }); cy += 6;
    });
    ctx.textAlign = 'center'; ctx.fillStyle = '#867d6e'; ctx.font = '16px sans-serif'; ctx.fillText('太虚观象 · 东方命理交互星盘（传统文化参考）', W / 2, H - 56);
    const a = document.createElement('a'); a.download = `太虚星图_${p.day.gan}${p.day.zhi}.png`; a.href = canvas.toDataURL('image/png'); a.click();
  }

  /* ================= 9. 全局事件绑定 ================= */
  function activateTab(tabId) {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tabId));
    document.querySelectorAll('.tab-pane').forEach(p => p.classList.toggle('active', p.id === `tab-${tabId}`));
  }

  function bindEvents() {
    $('y').addEventListener('change', rebuildDays);
    $('mo').addEventListener('change', rebuildDays);
    $('prov').addEventListener('change', () => { delete $('citySearch').dataset.place; $('citySearch').value = ''; });
    $('prov').addEventListener('change', () => fillCity());
    $('city').addEventListener('change', () => { delete $('citySearch').dataset.place; $('citySearch').value = ''; });
    $('city').addEventListener('change', () => fillArea());
    $('area').addEventListener('change', () => { delete $('citySearch').dataset.place; $('citySearch').value = ''; });
    $('area').addEventListener('change', syncCoords);
    document.querySelectorAll('input[name=calendar]').forEach(r => r.addEventListener('change', () => buildTimeControls(false)));

    document.querySelectorAll('[data-close]').forEach(el => el.addEventListener('click', () => closeAllModals()));
    closeAllModals(false); setDrawer(false);
    $('v4Sample').addEventListener('click', () => runQuickPreset());
    $('v4Single').addEventListener('click', () => openModal('singleModal'));
    $('sampleToSingle').addEventListener('click', () => { $('sampleDialog').close(); openModal('singleModal'); });
    $('brandHome').addEventListener('keydown', e => { if (['Enter',' '].includes(e.key)) { e.preventDefault(); showCompassStage(); } });
    document.addEventListener('keydown', e => {
      if ($('sampleDialog').open) return;
      const m = document.querySelector('.glass-modal.open');
      if (e.key === 'Escape') {
        if (m) closeAllModals(); else if ($('historyDrawer').classList.contains('open')) { setDrawer(false); $('historyToggle').focus(); }
      }
      if (m && e.key === 'Tab') {
        const items = [...m.querySelectorAll('button:not(:disabled),input:not(:disabled),select,summary')].filter(x => x.getClientRects().length);
        if (!items.length) return;
        const first=items[0], last=items[items.length-1];
        if (e.shiftKey && (document.activeElement===first || !items.includes(document.activeElement))) {e.preventDefault();last.focus();}
        else if (!e.shiftKey && document.activeElement===last) {e.preventDefault();first.focus();}
      }
    });
    if (loopback) document.querySelectorAll('.v4-transport').forEach(el => {el.textContent=' 当前是本机计算，不向公网提交。';});
    if (!canSend) document.querySelectorAll('.v4-transport').forEach(el => { el.textContent = ' 当前地址未启用 HTTPS，禁止发送生辰。'; });
    $('historyClear').addEventListener('click', () => {
      if (!confirm('清空此浏览器的全部命簿记录？此操作不能撤销。')) return;
      try { localStorage.removeItem(HISTORY_KEY); renderHistory(); $('historyClose').focus(); $('historyFeedback').textContent='此浏览器的命簿已清空。'; }
      catch { $('historyFeedback').textContent='浏览器阻止了清空，请在浏览器设置中清除本站数据。'; }
    });
    $('saveCurrent').addEventListener('click', () => {
      if (!saveEntry) return;
      try { saveHistory(saveEntry); $('saveFeedback').textContent = '已保存。仅此浏览器可见。'; }
      catch { $('saveFeedback').textContent = '浏览器未允许保存，排盘结果仍可查看。'; }
    });
    const quickCities = [['北京','116.41'],['上海','121.47'],['广州','113.26'],['深圳','114.06'],['杭州','120.15'],['成都','104.07'],['武汉','114.31'],['西安','108.94'],['重庆','106.55'],['南京','118.80'],['乌鲁木齐','87.62']];
    for (const s of ['A','B']) {
      const city=$('hpCity'+s), lon=$('hpLon'+s);
      for (const [name,value] of quickCities) city.add(new Option(name,value));
      city.addEventListener('change', () => { if (city.value) lon.value=city.value; });
      lon.addEventListener('input', () => { city.value=''; });
    }

    $('brandHome').addEventListener('click', showCompassStage);
    $('btnBackCompass').addEventListener('click', showCompassStage);
    $('btnReinput').addEventListener('click', () => openModal('singleModal'));

    document.querySelectorAll('.preset-chip').forEach(btn => btn.addEventListener('click', () => runQuickPreset(parseInt(btn.dataset.preset, 10))));
    $('baziForm').addEventListener('submit', e => { e.preventDefault(); submitSingle(false); });
    $('castingSkip').addEventListener('click', () => { if (castingResolve) castingResolve(); });

    document.querySelectorAll('.tab-btn').forEach(btn => btn.addEventListener('click', () => activateTab(btn.dataset.tab)));
    document.querySelectorAll('.mini-tab[data-radar]').forEach(btn => btn.addEventListener('click', () => {
      STATE.radarMode = btn.dataset.radar;
      document.querySelectorAll('.mini-tab[data-radar]').forEach(b => b.classList.toggle('active', b === btn));
      if (STATE.data) drawWuxingVisual();
    }));

    $('historyToggle').addEventListener('click', () => setDrawer(!$('historyDrawer').classList.contains('open')));
    $('historyClose').addEventListener('click', () => { setDrawer(false); $('historyToggle').focus(); });
    $('btnDownloadMd').addEventListener('click', () => {
      if (!STATE.data?.markdown) return;
      const blob = new Blob([STATE.data.markdown], { type: 'text/markdown;charset=utf-8' });
      const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = '太虚命盘解读.md'; a.click(); URL.revokeObjectURL(a.href);
    });
    $('btnPrint').addEventListener('click', () => window.print());
    $('btnPoster').addEventListener('click', exportPosterPng);
    $('btnToHepan').addEventListener('click', () => {
      if (STATE.req) {
        $('hpCityA').value = '';
        $('hpNameA').value = $('personName').value.trim() || '本命';
        $('hpBirthA').value = STATE.req.calendar === 'solar' ? STATE.req.birth.replace(' ', 'T') : '';
        document.querySelector(`input[name=hpGenderA][value="${STATE.req.gender}"]`).checked = true;
        $('hpLonA').value = STATE.req.lon;
      }
      openModal('hepanModal');
    });

    const bindHpImport = (selId, nameId, birthId, genderName, lonId) => {
      $(selId).addEventListener('change', () => {
        const idx = $(selId).value; if (idx === '') return;
        const item = loadHistory()[parseInt(idx, 10)]; if (!item) return;
        $(nameId).value = item.name || '命主';
        $(birthId).value = item.req.calendar === 'solar' ? item.req.birth.replace(' ', 'T') : '';
        const gr = document.querySelector(`input[name=${genderName}][value="${item.req.gender}"]`);
        if (gr) gr.checked = true;
        $(lonId).value = item.req.lon ?? ''; $('hpCity'+lonId.slice(-1)).value='';
      });
    };
    bindHpImport('hpHistoryA', 'hpNameA', 'hpBirthA', 'hpGenderA', 'hpLonA');
    bindHpImport('hpHistoryB', 'hpNameB', 'hpBirthB', 'hpGenderB', 'hpLonB');
    $('hepanForm').addEventListener('submit', submitHepan);
  }

  if (!reduced.matches) initCosmosCanvas();
  initHeroCompass();
  buildTimeControls(true);
  setupCitySearch();
  const geoReady = loadGeoTree();
  renderHistory();
  bindEvents();
})();
