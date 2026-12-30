// Signal · Mac 桌面小组件（Übersicht）
// 读网站上的同一份数据，设计和网页、手机大号小组件一致：上面是头条的封面，下面四条只用细线隔开。每 30 分钟刷新一次。
// 轻点：在默认浏览器里打开网站。按住 ⌥ Option 再拖：移动位置，松手后吸附到旁边的原生小组件并记住。
// 位置锁定：不按 ⌥ 拖不动；摆好之后也不会再自己挪。
//
// 对齐方式：直接读系统里原生小组件的实际位置（窗口位置，不需要额外权限），
// 以离得最近的原生小组件为基准，按它的格子（每格 180，小组件 163 + 间距 17）找最近的空位，
// 不会压住原生小组件。只在第一次出现、以及按 ⌥ 拖动松手时吸附，其余时间位置固定不动。
// 桌面上没有原生小组件时，退回按屏幕边缘对齐。

import { run } from "uebersicht";

const SITE = "https://y8553291-netizen.github.io/signal-brief/";

export const refreshFrequency = 30 * 60 * 1000;

// 按 Übersicht 窗口尺寸保存位置，越界时自动定位。
const POS_KEY = "signal-brief-pos-v2";
const LEGACY_POS_KEY = "daily-ai-news-pos-v3";
const screenKey = () => `${POS_KEY}@${window.innerWidth}x${window.innerHeight}`;
const readKey = (k) => {
  try {
    const p = JSON.parse(localStorage.getItem(k) || "null");
    if (p && Number.isFinite(p.left) && Number.isFinite(p.top)) return p;
  } catch (e) {}
  return null;
};
const fitsScreen = (p) => p.left >= 0 && p.top >= 0 && p.left + SIZE <= window.innerWidth + 1 && p.top + SIZE <= window.innerHeight + 1;
const loadPos = () => {
  const keys = [
    screenKey(),
    `${LEGACY_POS_KEY}@${window.innerWidth}x${window.innerHeight}`,
    POS_KEY,
    LEGACY_POS_KEY,
  ];
  for (const k of keys) {
    const p = readKey(k);
    if (p && fitsScreen(p)) return p;
  }
  return null;
};
const savePos = (p) => { try { localStorage.setItem(screenKey(), JSON.stringify(p)); } catch (e) {} };

const SIZE = 343;          // 和原生大号小组件同尺寸
const PITCH = 180;         // 原生网格每格
const CELL = PITCH * 2;    // Signal 占 2×2 格
const INSET = (CELL - SIZE) / 2; // 格子四周留出的间距（8.5）

// 读原生小组件的位置：列出屏幕上的窗口，挑出桌面层、尺寸是 180 整数倍的那些（就是原生小组件的格子），
// 同时拿到 Übersicht 窗口的位置，把屏幕坐标换成小组件坐标。
const PROBE = `osascript -l JavaScript -e 'ObjC.import("CoreGraphics");
var a = ObjC.deepUnwrap(ObjC.castRefToObject($.CGWindowListCopyWindowInfo(1, 0))) || [];
var o = { host: null, cells: [] };
var ok = function (v) { return v >= 179 && v <= 721 && Math.abs(v / 180 - Math.round(v / 180)) < 0.02; };
a.forEach(function (w) {
  var b = w.kCGWindowBounds, n = String(w.kCGWindowOwnerName || ""), L = w.kCGWindowLayer;
  if (!b) return;
  if (n.indexOf("bersicht") >= 0) { if (b.Width > 400 && (!o.host || b.Width * b.Height > o.host.w * o.host.h)) o.host = { x: b.X, y: b.Y, w: b.Width, h: b.Height }; return; }
  if (L < -2147483000 && ok(b.Width) && ok(b.Height)) o.cells.push({ x: b.X, y: b.Y, w: b.Width, h: b.Height });
});
JSON.stringify(o);'`;

const readNative = () =>
  run(PROBE)
    .then((out) => {
      const o = JSON.parse(out);
      const hx = o.host ? o.host.x : 0, hy = o.host ? o.host.y : 0;
      return o.cells
        .map((c) => ({ x: c.x - hx, y: c.y - hy, w: c.w, h: c.h }))
        .filter((c) => c.x + c.w > 0 && c.y + c.h > 0 && c.x < window.innerWidth && c.y < window.innerHeight);
    })
    .catch(() => []);

const overlaps = (a, b) => a.x < b.x + b.w - 1 && b.x < a.x + a.w - 1 && a.y < b.y + b.h - 1 && b.y < a.y + a.h - 1;

// 桌面上其他 Übersicht 小组件占的位置，摆放时避开
const otherWidgets = () =>
  Array.from(document.querySelectorAll(".zx, [data-widget-box]"))
    .filter((el) => !el.classList.contains("dan"))
    .map((el) => el.getBoundingClientRect())
    .filter((r) => r.width > 0 && r.height > 0)
    .map((r) => ({ x: r.left - INSET, y: r.top - INSET, w: r.width + INSET * 2, h: r.height + INSET * 2 }));

// 给定 Signal 左上角（小组件坐标），返回吸附后的位置
const snapTo = (left, top, cells) => {
  const W = window.innerWidth, H = window.innerHeight;
  const blocks = cells.concat(otherWidgets());
  const cx = left - INSET, cy = top - INSET; // 换成格子坐标
  const fits = (x, y) => x >= -1 && y >= -1 && x + CELL <= W + 1 && y + CELL <= H + 1;
  if (!blocks.length) {
    // 没有原生小组件与其他 Übersicht 小组件：靠哪边就按哪边的边距对齐
    const m = 8;
    const fromRight = cx + CELL / 2 > W / 2;
    const k = Math.max(0, Math.round((fromRight ? W - m - CELL - cx : cx - m) / PITCH));
    const x = fromRight ? W - m - CELL - k * PITCH : m + k * PITCH;
    const j = Math.max(0, Math.min(Math.floor((H - m - CELL) / PITCH), Math.round((cy - m) / PITCH)));
    return { left: x + INSET, top: m + j * PITCH + INSET };
  }
  // 以最近的原生小组件（无原生时以最近其他小组件）为基准，并避开所有已有小组件
  const anchors = cells.length ? cells : blocks;
  const d2 = (c) => (c.x + c.w / 2 - (cx + CELL / 2)) ** 2 + (c.y + c.h / 2 - (cy + CELL / 2)) ** 2;
  const anchor = anchors.reduce((a, c) => (d2(c) < d2(a) ? c : a));
  const i0 = Math.round((cx - anchor.x) / PITCH), j0 = Math.round((cy - anchor.y) / PITCH);
  let best = null;
  for (let di = -12; di <= 12; di++) {
    for (let dj = -8; dj <= 8; dj++) {
      const x = anchor.x + (i0 + di) * PITCH, y = anchor.y + (j0 + dj) * PITCH;
      if (!fits(x, y)) continue;
      const r = { x, y, w: CELL, h: CELL };
      if (blocks.some((c) => overlaps(r, c))) continue;
      const dist = (x - cx) ** 2 + (y - cy) ** 2;
      if (!best || dist < best.dist) best = { x, y, dist };
    }
  }
  if (!best) return { left, top }; // 找不到空位就原地不动
  return { left: best.x + INSET, top: best.y + INSET };
};

// 第一次出现：放在原生小组件那一列的正上方（放不下就找最近的空位）；没有原生小组件就放右上角
const defaultPos = (cells) => {
  if (!cells.length) return snapTo(window.innerWidth, 0, cells);
  const topmost = cells.reduce((a, c) => (c.y < a.y ? c : a));
  return snapTo(topmost.x + INSET, topmost.y - CELL + INSET, cells);
};

const saved = loadPos();
export const className = saved
  ? `left: ${saved.left}px; top: ${saved.top}px;`
  : `right: 24px; top: 24px;`;

const box = () => {
  const el = document.querySelector(".dan");
  return el ? el.parentElement : null; // Übersicht 包在外面、带定位的那一层
};
const moveBox = (b, p, animate) => {
  if (animate) {
    b.style.transition = "left .18s ease, top .18s ease";
    setTimeout(() => { b.style.transition = ""; }, 220);
  }
  Object.assign(b.style, { left: p.left + "px", top: p.top + "px", right: "auto", bottom: "auto" });
};

// 位置锁定：记过位置就不再自动挪。只有第一次出现（还没记过位置）时自动找空位摆好。
let dragging = null;
const placeFirstTime = () => {
  const b = box();
  if (!b || loadPos()) return;
  readNative().then((cells) => {
    if (dragging || loadPos()) return;
    const p = defaultPos(cells);
    moveBox(b, p, false);
    savePos(p);
  });
};
if (window.__signalTimer) { clearInterval(window.__signalTimer); window.__signalTimer = null; } // 清除可能遗留的定位定时器
setTimeout(placeFirstTime, 800);

// 窗口尺寸变化后，恢复对应屏幕的位置。
let lastSize = window.innerWidth + "x" + window.innerHeight;
if (window.__signalResize) window.removeEventListener("resize", window.__signalResize);
window.__signalResize = () => {
  const sz = window.innerWidth + "x" + window.innerHeight;
  if (sz === lastSize) return;
  lastSize = sz;
  setTimeout(() => {
    if (dragging) return;
    const b = box(), p = loadPos();
    if (b && p) moveBox(b, p, false);
    else placeFirstTime();
  }, 600);
};
window.addEventListener("resize", window.__signalResize);

// 按住 ⌥ 移动超过 4 像素算拖动；不按 ⌥ 时只能点击，拖了也不动
const onMouseDown = (e) => {
  if (e.button !== 0) return;
  const b = e.currentTarget.parentElement;
  const rect = b.getBoundingClientRect();
  dragging = { b, dx: e.clientX - rect.left, dy: e.clientY - rect.top, x0: e.clientX, y0: e.clientY, moved: false, canMove: e.altKey };
  const cellsP = e.altKey ? readNative() : Promise.resolve([]); // 按下时就开始读，松手时基本已经读完
  const move = (ev) => {
    if (!dragging) return;
    if (!dragging.moved && Math.hypot(ev.clientX - dragging.x0, ev.clientY - dragging.y0) < 4) return;
    dragging.moved = true;
    if (!dragging.canMove) return;
    const left = Math.max(0, Math.min(window.innerWidth - 60, ev.clientX - dragging.dx));
    const top = Math.max(0, Math.min(window.innerHeight - 60, ev.clientY - dragging.dy));
    Object.assign(dragging.b.style, { left: left + "px", top: top + "px", right: "auto", bottom: "auto" });
  };
  const up = () => {
    window.removeEventListener("mousemove", move);
    window.removeEventListener("mouseup", up);
    const d = dragging;
    if (!d) return;
    if (!d.moved) { dragging = null; open(); return; }
    if (!d.canMove) { dragging = null; return; } // 没按 ⌥：不动，也不打开
    const r = d.b.getBoundingClientRect();
    cellsP.then((cells) => {
      const p = snapTo(r.left, r.top, cells);
      moveBox(d.b, p, true);
      savePos(p);
      dragging = null;
    });
  };
  window.addEventListener("mousemove", move);
  window.addEventListener("mouseup", up);
  e.preventDefault();
};

export const initialState = { data: null, error: null };

export const command = (dispatch) =>
  fetch(SITE + "data/latest.json?t=" + Date.now(), { cache: "no-store" })
    .then((r) => {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    })
    .then((data) => dispatch({ type: "DATA", data }))
    .catch((e) => dispatch({ type: "ERROR", error: String(e) }));

export const updateState = (event, prev) => {
  if (event.type === "DATA") {
    if (event.data && event.data.cats) Object.assign(CATS, event.data.cats);
    return { data: event.data, error: null };
  }
  if (event.type === "ERROR") return { ...prev, error: event.error }; // 断网时保留上次内容
  return prev;
};

// 分类：[浅色文字, 深色文字, 分类名, 封面从上到下四段, 深色模式的纸]。内置值只是离线兜底，以 latest.json 的 cats 为准
const CATS = {
  model: ["#1957d2", "#9bbeff", "模型", "#0058d4", "#624eef", "#da66d9", "#ffc6a9", "#2a1950"],
  policy: ["#7d2fc8", "#d9abfb", "政策", "#6310d4", "#a617c9", "#fe5c8e", "#ffcd9d", "#381442"],
  product: ["#057743", "#7cdd93", "产品", "#007c60", "#018634", "#85d521", "#ffe06a", "#0d2e1d"],
  biz: ["#b84402", "#ffab69", "商业", "#c72219", "#ca4b01", "#ff9e14", "#ffe294", "#40190e"],
  china: ["#c1133a", "#fe9a9a", "中国", "#ab0353", "#d90231", "#fd704a", "#ffcd98", "#45111d"],
  research: ["#036e8b", "#5ed9e6", "研究", "#0269ab", "#037d85", "#3de2b9", "#ffeaad", "#012e35"],
};
const weekdayFormatter = new Intl.DateTimeFormat("zh-CN", {
  timeZone: "Asia/Tokyo", weekday: "long",
});
const cat = (c) => CATS[c] || CATS.model;
// 封面左上角的字：平时是分类名，当天有新模型或发布会时直接写明
const kick = (l) => (l.model ? "新模型" : l.special ? "发布会" : cat(l.cat)[2]);
// 断更提示：东京时间 9 点后还没有今天这一期（9 点前看昨天那期），日期后面标「还没更新」
const isStale = (d) => {
  const now = new Date(Date.now() + 9 * 36e5);
  const due = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()) - (now.getUTCHours() < 9 ? 864e5 : 0);
  return Date.parse(d + "T00:00:00Z") < due;
};
const longDate = (d) => {
  const dt = new Date(d + "T00:00:00+09:00");
  const [, month, day] = d.split("-").map(Number);
  return `${month}月${day}日 ${weekdayFormatter.format(dt)}`;
};
// 先激活访达，再打开网址，使「显示桌面」收起的浏览器窗口恢复。
// 头条是新模型卡或专题时，点开直接到那张卡；否则打开当天首页
let link = SITE;
const linkFor = (data) => {
  const l = data && data.lead;
  if (!l || !/^\d{4}-\d{2}-\d{2}$/.test(data.date || "")) return SITE;
  // 新模型卡挂在模型发布那天（可能早于今天），lead.date 是那一天
  const md = /^\d{4}-\d{2}-\d{2}$/.test(l.date || "") ? l.date : data.date;
  if (l.model && /^[a-z0-9-]+$/.test(l.model)) return `${SITE}?d=${md}&m=${l.model}`;
  if (l.special && /^[a-z0-9-]+$/.test(l.special)) return `${SITE}?d=${data.date}&s=${l.special}`;
  return SITE;
};
const open = () => run(`osascript -e 'tell application "Finder" to activate' >/dev/null 2>&1; sleep 0.15; open "${link}"`);

const CSS = `
.dan { --c4:#ffc6a9; --c5:#26203f; --bg:color-mix(in oklab, var(--c4) 20%, #fffaf6); --ink:var(--c5); --sub:#6b5e58; --line:color-mix(in oklab, var(--c4) 60%, #e6d6cc); --shadow:rgba(0,0,0,.12);
  width: 343px; height: 343px; display: flex; flex-direction: column; border-radius: 22px; corner-shape: squircle; overflow: hidden;
  background: var(--bg); color: var(--ink); box-shadow: 0 4px 16px var(--shadow); cursor: grab; user-select: none;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", sans-serif;
  -webkit-font-smoothing: antialiased; text-autospace: normal; }
@supports (corner-shape: squircle) { .dan { border-radius: 30px; } }
@media (prefers-color-scheme: dark) {
  .dan { --bg:var(--c5); --ink:color-mix(in oklab, var(--c4) 34%, #fff); --sub:#bdb0ab; --line:color-mix(in oklab, var(--c5) 80%, #fff); --shadow:rgba(0,0,0,.35); } }
.dan-pan { flex: none; box-sizing: border-box; height: 176px; padding: 16px; display: flex; flex-direction: column; color: #fff; overflow: hidden;
  background: linear-gradient(158deg, var(--c1), var(--c2) 58%, var(--c3) 88%, var(--c4)); }
.dan-d { font: 400 13px/1.2 -apple-system, "PingFang SC", sans-serif; text-autospace: no-autospace; }
.dan-d { color: color-mix(in oklab, var(--c4) 16%, #fff); }
.dan-d b { display: inline-block; margin-right: 7px; padding: 2px 7px; border-radius: 6px; font: 600 11px/1.35 -apple-system, "PingFang SC", sans-serif; color: var(--c5); background: var(--c4); }
.dan-t { color: color-mix(in oklab, var(--c4) var(--lit, 62%), #fff); margin-top: 6px; font: 600 20px/1.3 -apple-system, "PingFang SC", sans-serif; text-wrap: balance; display: -webkit-box;
  -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.dan-s { margin-top: 4px; text-wrap: pretty; font: 400 13px/1.4 -apple-system, "PingFang SC", sans-serif; display: -webkit-box;
  -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.dan-rows { flex: 1; min-height: 0; padding: 8px 16px; display: flex; flex-direction: column; }
.dan-row { flex: 1; min-height: 0; display: flex; align-items: center; font: 400 15px/1.3 -apple-system, "PingFang SC", sans-serif; }
.dan-row + .dan-row { border-top: .5px solid var(--line); }
.dan-row span { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.dan-empty { padding: 16px; font: 400 13px/1.6 -apple-system, "PingFang SC", sans-serif; color: var(--sub); }
.dan-empty b { display: block; color: var(--ink); font-size: 15px; margin-bottom: 4px; }
`;

// 封面底色：整块都是浓的分类色，越往下越亮越暖，和网页一致
const panel = (c) => {
  const s = cat(c)[6] ? cat(c) : CATS.model;
  return { "--c1": s[3], "--c2": s[4], "--c3": s[5], "--c4": s[6], "--lit": ["biz", "product", "research"].includes(c) ? "34%" : "62%", ...(s[7] ? { "--c5": s[7] } : {}) };
};

export const render = ({ data, error }) => {
  if (!data || !data.lead) {
    return (
      <div className="dan" onMouseDown={onMouseDown}>
        <style dangerouslySetInnerHTML={{ __html: CSS }} />
        <div className="dan-empty">
          <b>Signal</b>
          {error ? "现在连不上网，连上后会自己更新。" : "正在打开…"}
        </div>
      </div>
    );
  }
  const lead = data.lead;
  link = linkFor(data);
  return (
    <div className="dan" style={panel(lead.cat)} onMouseDown={onMouseDown} title="点一下打开 Signal，按住 ⌥ 拖动可以换位置">
      <style dangerouslySetInnerHTML={{ __html: CSS }} />
      <div className="dan-pan">
        <span className="dan-d"><b>{kick(lead)}</b>{longDate(data.date) + (isStale(data.date) ? " 还没更新" : "")}</span>
        <div className="dan-t">{lead.model || lead.special ? lead.title : data.headline || lead.title}</div>
        {lead.summary ? <div className="dan-s">{lead.summary}</div> : null}
      </div>
      <div className="dan-rows">
        {(data.items || []).slice(0, 4).map((it, i) => (
          <div className="dan-row" key={i}><span>{it.title}</span></div>
        ))}
      </div>
    </div>
  );
};

// signal-widget:end（更新脚本靠这一行确认文件下载完整，保持在最后）
