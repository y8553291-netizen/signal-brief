// Signal · 桌面小组件（Scriptable）
// 用法：在 Scriptable 里新建脚本，整段粘贴，命名为「Signal」。
// 然后长按主屏 → 添加小组件 → Scriptable → 选尺寸 → 编辑小组件 → Script 选「Signal」。
// 和网页同一套：头条的标题写在分类色的封面上，其余新闻在白纸上只用细线隔开。字号只用 11 / 13 / 15 / 17 / 20，间距取 4 的倍数，日期写成「12月20日」。
// 小尺寸：头条；中号：左边头条、右边三条；大号：上面头条加一句摘要、下面四条。锁屏也能用。点小组件打开网页。

const SITE = "https://y8553291-netizen.github.io/signal-brief/";

// 每个分类：[浅色文字, 深色文字, 分类名, 封面从上到下四段, 深色模式的纸]。内置值只是离线兜底，以 latest.json 的 cats 为准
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
const C = {
  bg: Color.dynamic(new Color("#fffbf7"), new Color("#301f23")),
  ink: Color.dynamic(new Color("#241c1a"), new Color("#f7f1ed")),
  sub: Color.dynamic(new Color("#6b5e58"), new Color("#bdb0ab")),
  line: Color.dynamic(new Color("#eaddd5"), new Color("#503c40")),
};
const cat = (c) => CATS[c] || CATS.model;
// 封面左上角的字：平时是分类名，当天有新模型或发布会时直接写明
const kick = (lead) => lead.model ? "新模型" : lead.special ? "发布会" : cat(lead.cat)[2];

// 封面底色：整块都是浓的分类色，越往下越亮越暖，和网页一致。白字写在上面浓的部分
function coverGradient(c) {
  const s = cat(c)[6] ? cat(c) : CATS.model;
  const g = new LinearGradient();
  g.colors = [3, 4, 5, 6].map((i) => new Color(s[i]));
  g.locations = [0, 0.58, 0.88, 1];
  g.startPoint = new Point(0.3, 0);
  g.endPoint = new Point(0.7, 1);
  return g;
}

// 两个颜色按比例调：p 是 a 占多少
const mix = (a, b, p) => "#" + [1, 3, 5].map((i) => Math.round(parseInt(a.slice(i, i + 2), 16) * p + parseInt(b.slice(i, i + 2), 16) * (1 - p)).toString(16).padStart(2, "0")).join("");
// 当天头条的一套色：标签底、标签字、封面上的字、纸、纸上的字、细线
function tones(c) {
  const s = cat(c)[7] ? cat(c) : CATS.model, warm = s[6], night = s[7];
  const both = (a, b) => Color.dynamic(new Color(a), new Color(b));
  return {
    tag: new Color(warm), tagInk: new Color(night), title: new Color(mix(warm, "#ffffff", ["biz", "product", "research"].includes(c) ? 0.34 : 0.62)), text: new Color(mix(warm, "#ffffff", 0.16)),
    bg: both(mix(warm, "#fffaf6", 0.2), night), ink: both(night, mix(warm, "#ffffff", 0.34)), line: both(mix(warm, "#e6d6cc", 0.6), mix(night, "#ffffff", 0.8)),
  };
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
  const k = tones(lead.cat);
  const tag = top.addStack();
  tag.backgroundColor = k.tag;
  tag.cornerRadius = 6;
  tag.setPadding(2, 6, 2, 6);
  text(tag, kick(lead), Font.semiboldSystemFont(11), k.tagInk, 1);
  top.addSpacer(6);
  fit(text(top, dateLabel, Font.systemFont(13), k.text, 1), 0.7);
  top.addSpacer();
  p.addSpacer(6);
  const line = (s, font, color, lines) => {
    const r = p.addStack();
    r.layoutHorizontally();
    fit(text(r, s, font, color, lines));
    r.addSpacer();
  };
  line(title, Font.semiboldSystemFont(titleSize), k.title, summary ? 2 : 5);
  if (summary) { p.addSpacer(4); line(summary, Font.systemFont(13), k.text, 2); }
  p.addSpacer();
  return p;
}

// 其余新闻：只用细线隔开，上下间距平均分
function rows(parent, items, size, k) {
  items.forEach((it, i) => {
    if (i) {
      parent.addSpacer();
      const d = parent.addStack();
      d.size = new Size(0, 1);
      d.layoutHorizontally();
      d.addSpacer();
      d.backgroundColor = k.line;
      parent.addSpacer();
    }
    const r = parent.addStack();
    r.layoutHorizontally();
    fit(text(r, it.title, Font.systemFont(size), k.ink, 2), 0.85);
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

  // 纸跟着头条的颜色走，和网页一致
  const k = tones(data ? data.lead.cat : "model");
  w.backgroundColor = k.bg;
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
    rows(r, three.some((it) => it.title.length > 24) ? three.slice(0, 2) : three, 13, k);
    return w;
  }

  // large / extraLarge
  cover(w, lead, title, longDate(data.date) + (isStale(data.date) ? " 还没更新" : ""), new Size(0, 158), 20, lead.summary || " ");
  const b = w.addStack();
  b.layoutVertically();
  b.setPadding(16, 16, 16, 16);
  rows(b, data.items.slice(0, fam === "extraLarge" ? 5 : 4), 15, k);
  return w;
}

const widget = await build();
if (config.runsInWidget) {
  Script.setWidget(widget);
} else {
  await widget.presentLarge();
}
Script.complete();
