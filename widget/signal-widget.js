// Signal · 桌面小组件（Scriptable）
// 用法：在 Scriptable 里新建脚本，整段粘贴，命名为「Signal」。
// 然后长按主屏 → 添加小组件 → Scriptable → 选尺寸 → 编辑小组件 → Script 选「Signal」。
// 和网页同一套：头条的标题写在分类色的封面上，其余新闻在白纸上只用细线隔开。字号只用 11 / 13 / 15 / 17 / 20，间距取 4 的倍数，日期写成「12月20日」。
// 小尺寸：头条；中号：左边头条、右边三条；大号：上面头条加一句摘要、下面四条。锁屏也能用。点小组件打开网页。

const SITE = "https://y8553291-netizen.github.io/signal-brief/";

// 每个分类：[浅色, 深色, 分类名, 浅色封面, 深色封面]，封面三个颜色是主色、下沿、右上角的光。内置值只是离线兜底，以 latest.json 的 cats 为准
const CATS = {
  model: ["#0071e3", "#2997ff", "模型", ["#0e62c6", "#0646af", "#1582df"], ["#0953b0", "#043594", "#1275d1"]],
  policy: ["#8944ab", "#bf5af2", "政策", ["#7f3bc1", "#6022ad", "#a95bdf"], ["#6e2bb3", "#4d0c98", "#9449cd"]],
  product: ["#1a8a4a", "#30d158", "产品", ["#12804c", "#0d6549", "#159249"], ["#0d6c43", "#09503b", "#148b4b"]],
  biz: ["#d45a00", "#ff9f0a", "商业", ["#bb5211", "#a5360b", "#c46315"], ["#a6430e", "#892408", "#c36213"]],
  china: ["#d70015", "#ff453a", "中国", ["#c51d28", "#9f0f2a", "#e24134"], ["#ae1226", "#7e0923", "#d4302e"]],
  research: ["#00809a", "#40c8e0", "研究", ["#12748d", "#0d5775", "#18899b"], ["#106179", "#074561", "#138295"]],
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
// 封面左上角的字：平时是分类名，当天有新模型或发布会时直接写明
const kick = (lead) => lead.model ? "新模型" : lead.special ? "发布会" : cat(lead.cat)[2];

// 封面底色：右上角一片光，往左下变深，上面一律白字。浅色和深色主屏各用一套颜色
function coverGradient(c) {
  const day = cat(c)[3] || CATS.model[3], night = cat(c)[4] || day;
  const g = new LinearGradient();
  g.colors = [2, 0, 1].map((i) => Color.dynamic(new Color(day[i]), new Color(night[i])));
  g.locations = [0, 0.5, 1];
  g.startPoint = new Point(1, 0);
  g.endPoint = new Point(0.2, 1);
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

// 封面：上面一行分类和日期，标题靠下。每一行里加一个弹性空白，否则 Scriptable 的 stack 会缩到内容宽度
function cover(parent, lead, title, dateLabel, size, titleSize, summary) {
  const p = parent.addStack();
  p.size = size;
  p.backgroundGradient = coverGradient(lead.cat);
  p.setPadding(16, 16, 16, 12);
  p.layoutVertically();
  const top = p.addStack();
  top.layoutHorizontally();
  text(top, kick(lead), Font.semiboldSystemFont(13), Color.white(), 1);
  top.addSpacer(6);
  fit(text(top, dateLabel, Font.systemFont(13), Color.white(), 1), 0.7);
  top.addSpacer();
  p.addSpacer();
  const line = (s, font, lines) => {
    const r = p.addStack();
    r.layoutHorizontally();
    fit(text(r, s, font, Color.white(), lines));
    r.addSpacer();
  };
  line(title, Font.semiboldSystemFont(titleSize), summary ? 2 : 5);
  if (summary) { p.addSpacer(4); line(summary, Font.systemFont(13), 2); }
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
