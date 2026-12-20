// Signal · 桌面小组件（Scriptable）
// 用法：在 Scriptable 里新建脚本，整段粘贴，命名为「Signal」。
// 然后长按主屏 → 添加小组件 → Scriptable → 选尺寸 → 编辑小组件 → Script 选「Signal」。
// 设计规则和网页一致：字号只用 11 / 13 / 15 / 17 / 20（色块大字除外），间距取 4 的倍数，日期写成「12月20日」。
// 小尺寸：头条；中号：头条 + 两条必看；大号：头条 + 一句摘要 + 4 条动态。锁屏也能用。点小组件打开网页。

const SITE = "https://y8553291-netizen.github.io/signal-brief/";

// 每个分类：[浅色主屏的颜色, 深色主屏的颜色, 色块上的大字]。内置值只是离线兜底，以 latest.json 的 cats 为准
const CATS = {
  model:    ["#0071e3", "#2997ff", "模型"],
  policy:   ["#8944ab", "#bf5af2", "政策"],
  product:  ["#1a8a4a", "#30d158", "产品"],
  biz:      ["#d45a00", "#ff9f0a", "商业"],
  china:    ["#d70015", "#ff453a", "中国"],
  research: ["#00809a", "#40c8e0", "研究"],
};
const weekdayFormatter = new Intl.DateTimeFormat("zh-CN", {
  timeZone: "Asia/Tokyo", weekday: "long",
});
const C = {
  bg:   Color.dynamic(new Color("#ffffff"), new Color("#1c1c1e")),
  ink:  Color.dynamic(new Color("#1d1d1f"), new Color("#f5f5f7")),
  sub:  Color.dynamic(new Color("#6e6e73"), new Color("#98989d")),
  line: Color.dynamic(new Color("#e5e5ea"), new Color("#38383a")),
};
const cat = (c) => CATS[c] || CATS.model;
const catColor = (c) => Color.dynamic(new Color(cat(c)[0]), new Color(cat(c)[1]));

// 把颜色往白色或黑色方向混一点，做色块的渐变
function mix(hex, toward, t) {
  const n = (h) => parseInt(h, 16);
  const a = [n(hex.slice(1, 3)), n(hex.slice(3, 5)), n(hex.slice(5, 7))];
  const b = toward === "white" ? [255, 255, 255] : [0, 0, 0];
  return "#" + a.map((v, i) => Math.round(v + (b[i] - v) * t).toString(16).padStart(2, "0")).join("");
}
function panelGradient(c) {
  const [l, d] = cat(c);
  const g = new LinearGradient();
  g.colors = [
    Color.dynamic(new Color(mix(l, "white", 0.22)), new Color(mix(d, "white", 0.18))),
    Color.dynamic(new Color(l), new Color(d)),
    Color.dynamic(new Color(mix(l, "black", 0.14)), new Color(mix(d, "black", 0.18))),
  ];
  g.locations = [0, 0.55, 1];
  g.startPoint = new Point(1, 0);
  g.endPoint = new Point(0, 1);
  return g;
}

// 取数据：联网失败时用上次缓存
const fm = FileManager.local();
const cachePath = fm.joinPath(fm.cacheDirectory(), "signal-brief-latest.json");
async function getData() {
  try {
    const req = new Request(SITE + "data/latest.json?t=" + Date.now());
    req.timeoutInterval = 12;
    const data = await req.loadJSON();
    if (!data || !data.date || !data.lead) throw new Error("empty");
    fm.writeString(cachePath, JSON.stringify(data));
    return data;
  } catch (e) {
    return fm.fileExists(cachePath) ? JSON.parse(fm.readString(cachePath)) : null;
  }
}
// 日期统一写成「12月20日」，和网页一致
function shortDate(d) {
  const [, month, day] = d.split("-").map(Number);
  return `${month}月${day}日`;
}
function longDate(d) {
  const dt = new Date(d + "T00:00:00+09:00");
  const [, month, day] = d.split("-").map(Number);
  return `${month}月${day}日 ${weekdayFormatter.format(dt)}`;
}

// 断更提示：东京时间 9 点后还没有今天这一期（9 点前看昨天那期），日期后面标「未更新」
function isStale(d) {
  const now = new Date(Date.now() + 9 * 36e5);
  const due = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()) - (now.getUTCHours() < 9 ? 864e5 : 0);
  return Date.parse(d + "T00:00:00Z") < due;
}

function text(stack, s, font, color, lines) {
  const t = stack.addText(s);
  t.font = font;
  t.textColor = color;
  if (lines) t.lineLimit = lines;
  return t;
}

// 窄色块里「12月20日 · 未更新」放不下时整体缩小一点，不截断
const fit = (t) => { t.minimumScaleFactor = 0.8; return t; };

// 色块：左上角日期，大字分类
function panel(parent, lead, dateLabel, size, bigSize, horizontal) {
  const p = parent.addStack();
  p.size = size;
  p.backgroundGradient = panelGradient(lead.cat);
  p.setPadding(12, 16, 12, 16);
  if (horizontal) {
    p.layoutHorizontally();
    fit(text(p, dateLabel, Font.semiboldSystemFont(11), Color.white(), 1));
    p.addSpacer();
    const col = p.addStack();
    col.layoutVertically();
    col.addSpacer();
    text(col, cat(lead.cat)[2], Font.boldSystemFont(bigSize), Color.white());
  } else {
    // 宽度设为 0 时，Scriptable 的 stack 会缩到内容宽度；每一行里加一个弹性空白，让色块撑满整行
    p.layoutVertically();
    const top = p.addStack();
    top.layoutHorizontally();
    fit(text(top, dateLabel, Font.semiboldSystemFont(11), Color.white(), 1));
    top.addSpacer();
    p.addSpacer();
    const bottom = p.addStack();
    bottom.layoutHorizontally();
    text(bottom, cat(lead.cat)[2], Font.boldSystemFont(bigSize), Color.white());
    bottom.addSpacer();
  }
  return p;
}

function rows(parent, items, size) {
  // 分隔线同理：用弹性空白把它撑满整行，否则宽度为 0 看不见
  const d = parent.addStack();
  d.size = new Size(0, 1);
  d.layoutHorizontally();
  d.addSpacer();
  d.backgroundColor = C.line;
  parent.addSpacer(8);
  items.forEach((it, i) => {
    const r = parent.addStack();
    r.layoutHorizontally();
    r.centerAlignContent();
    r.spacing = 8;
    const dot = r.addStack();
    dot.size = new Size(6, 6);
    dot.cornerRadius = 3;
    dot.backgroundColor = catColor(it.cat);
    text(r, it.title, Font.systemFont(size), C.ink, 1);
    if (i < items.length - 1) parent.addSpacer(8);
  });
}

async function build() {
  const data = await getData();
  if (data && data.cats) Object.assign(CATS, data.cats);
  const fam = config.widgetFamily || "medium";
  const w = new ListWidget();
  w.url = SITE;
  w.refreshAfterDate = new Date(Date.now() + 30 * 60 * 1000);

  // 锁屏
  if (fam === "accessoryInline") {
    w.addText(data ? data.lead.title : "Signal");
    return w;
  }
  if (fam === "accessoryRectangular") {
    text(w, data ? `${shortDate(data.date)}${isStale(data.date) ? " · 未更新" : ""} · ${cat(data.lead.cat)[2]}` : "Signal", Font.semiboldSystemFont(11), Color.white());
    text(w, data ? data.lead.title : "暂无内容", Font.systemFont(13), Color.white(), 2);
    return w;
  }
  if (fam === "accessoryCircular") {
    const t = text(w, data ? String(data.count) : "–", Font.boldSystemFont(20), Color.white());
    t.centerAlignText();
    const s = text(w, "条", Font.systemFont(11), Color.white());
    s.centerAlignText();
    return w;
  }

  w.backgroundColor = C.bg;
  w.setPadding(0, 0, 0, 0);

  if (!data) {
    w.setPadding(16, 16, 16, 16);
    text(w, "Signal", Font.semiboldSystemFont(11), C.sub);
    w.addSpacer();
    text(w, "联网后会自动显示今天的内容。", Font.systemFont(13), C.ink);
    w.addSpacer();
    return w;
  }
  const lead = data.lead;
  const flag = isStale(data.date) ? " · 未更新" : "";
  const musts = data.items.filter((it) => it.tier === "must");
  // 头条是新模型卡或专题时，点小组件直接打开那张卡（新模型卡挂在发布那天，lead.date 是那一天）
  if (lead.model) w.url = `${SITE}?d=${lead.date || data.date}&m=${lead.model}`;
  else if (lead.special) w.url = `${SITE}?d=${data.date}&s=${lead.special}`;

  if (fam === "small") {
    panel(w, lead, shortDate(data.date) + flag, new Size(0, 64), 24, true);
    const b = w.addStack();
    b.layoutVertically();
    b.setPadding(8, 16, 12, 16);
    text(b, lead.title, Font.boldSystemFont(15), C.ink, 4);
    w.addSpacer();
    return w;
  }

  if (fam === "medium") {
    const root = w.addStack();
    root.layoutHorizontally();
    panel(root, lead, shortDate(data.date) + flag, new Size(118, 0), 30, false);
    const r = root.addStack();
    r.layoutVertically();
    r.setPadding(12, 16, 12, 16);
    text(r, lead.title, Font.boldSystemFont(15), C.ink, 3);
    r.addSpacer();
    rows(r, (musts.length ? musts : data.items).slice(0, 2), 13);
    return w;
  }

  // large / extraLarge
  panel(w, lead, longDate(data.date) + flag, new Size(0, 118), 40, false);
  const b = w.addStack();
  b.layoutVertically();
  b.setPadding(12, 16, 16, 16);
  text(b, lead.title, Font.boldSystemFont(17), C.ink, 2);
  b.addSpacer(4);
  if (lead.summary) text(b, lead.summary, Font.systemFont(13), C.sub, 2);
  b.addSpacer();
  rows(b, data.items.slice(0, fam === "extraLarge" ? 5 : 4), 13);
  w.addSpacer();
  return w;
}

const widget = await build();
if (config.runsInWidget) {
  Script.setWidget(widget);
} else {
  await widget.presentLarge();
}
Script.complete();
