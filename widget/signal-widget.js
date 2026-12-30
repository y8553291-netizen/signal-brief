// Signal · 桌面小组件（Scriptable）
// 用法：在 Scriptable 里新建脚本，整段粘贴，命名为「Signal」。
// 然后长按主屏 → 添加小组件 → Scriptable → 选尺寸 → 编辑小组件 → Script 选「Signal」。
// 和网页同一套：头条的标题写在分类色的封面上，其余新闻在白纸上只用细线隔开。字号只用 11 / 13 / 15 / 17 / 20，间距取 4 的倍数，日期写成「12月20日」。
// 小尺寸：头条；中号：左边头条、右边三条；大号：上面头条加一句摘要、下面四条。锁屏也能用。点小组件打开网页。

const SITE = "https://y8553291-netizen.github.io/signal-brief/";

// 每个分类：[浅色文字, 深色文字, 分类名, 封面从上到下四段, 深色模式的纸]。内置值只是离线兜底，以 latest.json 的 cats 为准
const CATS = {
  model: ["#3446f5", "#a9b8ff", "模型", "#0050e6", "#3d50ff", "#a06cff", "#c4e6ff", "#b0d0ff", "#002d68"],
  policy: ["#8d1cd0", "#e0a8ff", "政策", "#6620d8", "#9a22e0", "#ff52b2", "#ffbfe4", "#dab8ff", "#401761"],
  product: ["#007a38", "#7fe09a", "产品", "#00754f", "#00853e", "#5ccf3c", "#d3f577", "#90e4a8", "#023b1b"],
  biz: ["#c04000", "#ffb27a", "商业", "#cc2a1a", "#cf4500", "#ffa21a", "#ffe07a", "#febf87", "#492701"],
  china: ["#c90833", "#ff9da6", "中国", "#ad0050", "#d90a38", "#ff7a4d", "#ffcfae", "#ffb8bd", "#60001c"],
  research: ["#007186", "#5fdcea", "研究", "#005fc0", "#007d95", "#1fcbae", "#a2f5dc", "#88deeb", "#02373e"],
};
const weekdayFormatter = new Intl.DateTimeFormat("zh-CN", {
  timeZone: "Asia/Tokyo", weekday: "long",
});
const C = {
  bg: Color.dynamic(new Color("#ffffff"), new Color("#1c1c1c")),
  ink: Color.dynamic(new Color("#1a191c"), new Color("#f5f5f5")),
  sub: Color.dynamic(new Color("#66646b"), new Color("#a9a9a9")),
  line: Color.dynamic(new Color("#e3e2e6"), new Color("#393939")),
};
const cat = (c) => CATS[c] || CATS.model;
// 封面左上角的字：平时是分类名，当天有新模型或发布会时直接写明
const kick = (lead) => lead.model ? "新模型" : lead.special ? "发布会" : cat(lead.cat)[2];

// 封面底色：当天头条的分类色，和网页一致。其余地方全是中性的白、灰、黑，不掺分类色
function coverGradient(c) {
  const s = cat(c)[5] ? cat(c) : CATS.model;
  const g = new LinearGradient();
  g.colors = [3, 4, 5].map((i) => new Color(s[i]));
  g.locations = [0, 0.75, 1];
  g.startPoint = new Point(0.3, 0);
  g.endPoint = new Point(0.7, 1);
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

// 断更提示：东京时间 9 点后还没有今天这一期（9 点前看昨天那期），日期后面标「还没更新」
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

// 放不下时整体缩小一点，不截断
const fit = (t, k = 0.8) => { t.minimumScaleFactor = k; return t; };

// 封面：从上往下是分类和日期、标题、摘要，底下留给变亮的那一段。每一行里加一个弹性空白，否则 Scriptable 的 stack 会缩到内容宽度
function cover(parent, lead, title, dateLabel, size, titleSize, summary) {
  const p = parent.addStack();
  p.size = size;
  p.backgroundGradient = coverGradient(lead.cat);
  p.setPadding(16, 16, 16, 12);
  p.layoutVertically();
  const top = p.addStack();
  top.layoutHorizontally();
  top.centerAlignContent();
  const tag = top.addStack();
  tag.backgroundColor = Color.white();
  tag.cornerRadius = 6;
  tag.setPadding(2, 6, 2, 6);
  text(tag, kick(lead), Font.semiboldSystemFont(11), new Color(cat(lead.cat)[4]), 1);
  top.addSpacer(6);
  fit(text(top, dateLabel, Font.systemFont(13), Color.white(), 1), 0.7);
  top.addSpacer();
  p.addSpacer(6);
  const line = (s, font, color, lines) => {
    const r = p.addStack();
    r.layoutHorizontally();
    fit(text(r, s, font, color, lines));
    r.addSpacer();
  };
  line(title, Font.semiboldSystemFont(titleSize), Color.white(), summary ? 2 : 5);
  if (summary) { p.addSpacer(4); line(summary, Font.systemFont(13), Color.white(), 2); }
  p.addSpacer();
  return p;
}

// 其余新闻：只用细线隔开，上下间距平均分
function rows(parent, items, size) {
  items.forEach((it, i) => {
    if (i) {
      parent.addSpacer();
      const d = parent.addStack();
      d.size = new Size(0, 1);
      d.layoutHorizontally();
      d.addSpacer();
      d.backgroundColor = C.line;
      parent.addSpacer();
    }
    const r = parent.addStack();
    r.layoutHorizontally();
    fit(text(r, it.title, Font.systemFont(size), C.ink, 2), 0.85);
    r.addSpacer();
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
    w.addText(data ? data.headline || data.lead.title : "Signal");
    return w;
  }
  if (fam === "accessoryRectangular") {
    text(w, data ? `${shortDate(data.date)}${isStale(data.date) ? " · 还没更新" : ""} · ${kick(data.lead)}` : "Signal", Font.semiboldSystemFont(11), Color.white());
    text(w, data ? data.lead.title : "还没有内容", Font.systemFont(13), Color.white(), 2);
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
    text(w, "连上网就会显示今天的新闻。", Font.systemFont(13), C.ink);
    w.addSpacer();
    return w;
  }
  const lead = data.lead;
  // 当天新写了模型卡或专题时头条是它，用它的标题；平时用更短的当天标题
  const title = lead.model || lead.special ? lead.title : data.headline || lead.title;
  const date = shortDate(data.date) + (isStale(data.date) ? " 还没更新" : "");
  // 头条是新模型卡或专题时，点小组件直接打开那张卡（新模型卡挂在发布那天，lead.date 是那一天）
  if (lead.model) w.url = `${SITE}?d=${lead.date || data.date}&m=${lead.model}`;
  else if (lead.special) w.url = `${SITE}?d=${data.date}&s=${lead.special}`;

  if (fam === "small") {
    cover(w, lead, title, date, new Size(0, 0), 17);
    return w;
  }

  if (fam === "medium") {
    const root = w.addStack();
    root.layoutHorizontally();
    cover(root, lead, title, date, new Size(156, 0), 17);
    const r = root.addStack();
    r.layoutVertically();
    r.setPadding(14, 16, 14, 16);
    // 有特别长的标题时少放一条，保证每条都完整显示
    const three = data.items.slice(0, 3);
    rows(r, three.some((it) => it.title.length > 24) ? three.slice(0, 2) : three, 13);
    return w;
  }

  // large / extraLarge
  cover(w, lead, title, longDate(data.date) + (isStale(data.date) ? " 还没更新" : ""), new Size(0, 158), 20, lead.summary || " ");
  const b = w.addStack();
  b.layoutVertically();
  b.setPadding(16, 16, 16, 16);
  rows(b, data.items.slice(0, fam === "extraLarge" ? 5 : 4), 15);
  return w;
}

const widget = await build();
if (config.runsInWidget) {
  Script.setWidget(widget);
} else {
  await widget.presentLarge();
}
Script.complete();
