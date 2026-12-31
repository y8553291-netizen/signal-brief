// Signal · 桌面小组件（Scriptable）
// 用法：在 Scriptable 里新建脚本，整段粘贴，命名为「Signal」。
// 然后长按主屏 → 添加小组件 → Scriptable → 选尺寸 → 编辑小组件 → Script 选「Signal」。
// 和网页同一套：头条是一面分类色的墙，墙上一件白色造型，标题写在上面；其余新闻在旁边或下面的白纸上，只用细线隔开。字号只用 11 / 13 / 15 / 17 / 23，日期写成「12月20日」。
// 小号：头条；中号：左边头条、右边三条；大号：上面头条、下面四条。锁屏也能用。点小组件打开网页。

const SITE = "https://y8553291-netizen.github.io/signal-brief/";

// 每个分类：[浅色文字, 深色文字, 分类名, 封面底色]。内置值只是离线兜底，以 latest.json 的 cats 为准
const CATS = {
  model: ["#1546e0", "#8fb0ff", "模型", "#1c45e4"],
  policy: ["#6a35d8", "#c3a8ff", "政策", "#6a36dc"],
  product: ["#00784a", "#74d6a0", "产品", "#107e49"],
  biz: ["#c93600", "#ff9a6e", "商业", "#d5370e"],
  china: ["#c9183f", "#ff9aa6", "中国", "#d51e3e"],
  research: ["#007392", "#74cfe4", "研究", "#107695"],
};
const weekdayFormatter = new Intl.DateTimeFormat("zh-CN", {
  timeZone: "Asia/Tokyo", weekday: "long",
});
const C = {
  bg: Color.dynamic(new Color("#ffffff"), new Color("#101318")),
  ink: Color.dynamic(new Color("#131821"), new Color("#eceef2")),
  sub: Color.dynamic(new Color("#5f636b"), new Color("#a0a6b0")),
  line: Color.dynamic(new Color("#d9dbdf"), new Color("#30353e")),
};
const cat = (c) => CATS[c] || CATS.model;
// 封面左上角的字：平时是分类名，当天有新模型或发布会时直接写明
const kick = (lead) => lead.model ? "新模型" : lead.special ? "发布会" : cat(lead.cat)[2];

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
// 头条的画面：m 是横的（大号），s 是方的（小号和中号）。下载过的留在缓存里；拿不到就只有底色，字照常显示
async function getArt(lead, kind) {
  const name = `${/^[a-z]+$/.test(lead.art || "") ? lead.art : "bowl"}-${CATS[lead.cat] ? lead.cat : "model"}-${kind}.jpg`;
  const path = fm.joinPath(fm.cacheDirectory(), "signal-art-" + name);
  try {
    if (fm.fileExists(path)) return fm.readImage(path);
    const req = new Request(SITE + "art/w/" + name);
    req.timeoutInterval = 12;
    const img = await req.loadImage();
    if (req.response.statusCode !== 200 || !img) return null;
    fm.writeImage(path, img);
    return img;
  } catch (e) {
    return null;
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

// 封面。横的：左边是分类、日期和标题，右边是画面；方的：画面在上，标题在下
function cover(parent, lead, title, dateLabel, img, size, square) {
  let p = parent.addStack();
  p.size = size;
  // 小号整个小组件就是封面，画面铺在小组件上；中号和大号只铺在封面这一块
  const box = size.width || size.height ? p : parent;
  box.backgroundColor = new Color(cat(lead.cat)[3]);
  if (img) box.backgroundImage = img;
  // 限定了宽度时把留白放在里面一层，免得留白把封面撑宽
  if (size.width) p = p.addStack();
  p.setPadding(14, size.width ? 14 : 16, 14, size.width ? 6 : 14);
  p.layoutVertically();
  const line = (s, font, lines, width) => {
    const r = p.addStack();
    r.layoutHorizontally();
    if (width) r.size = new Size(width, 0);
    fit(text(r, s, font, Color.white(), lines), 0.7);
    r.addSpacer();
  };
  if (square) p.addSpacer();
  if (!square || dateLabel) line(square ? dateLabel : `${kick(lead)}　${dateLabel}`, Font.boldSystemFont(square ? 11 : 13), 1);
  if (!square) p.addSpacer();
  line(title, Font.heavySystemFont(square ? 17 : 23), square && title.length <= 22 ? 3 : 4, square ? 0 : 178);
  return p;
}

// 其余新闻：分类名用自己的颜色，只用细线隔开，上下间距平均分。narrow 是中号右边那一栏，地方窄，分类名换成一个同色的小方块
function rows(parent, items, size, narrow) {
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
    const c = cat(it.cat);
    const tint = Color.dynamic(new Color(c[0]), new Color(c[1]));
    if (narrow) {
      const m = r.addStack();
      m.layoutVertically();
      m.addSpacer(5);
      const q = m.addStack();
      q.size = new Size(6, 6);
      q.backgroundColor = tint;
      r.addSpacer(7);
    } else {
      text(r, c[2], Font.boldSystemFont(size - 2), tint, 1);
      r.addSpacer(10);
    }
    fit(text(r, it.title, Font.semiboldSystemFont(size), C.ink, narrow || 2), 0.85);
    r.addSpacer();
  });
}

// 中号右边放几条、多大字：先估每条占几行，三条都在两行内就放三条，放不下先小一号，再不行少放一条，标题始终完整
const COVER = 140;
function side(items, most) {
  const s = Device.screenSize(), sw = Math.min(s.width, s.height);
  // 各种屏幕上中号小组件的宽度（iPad 按最窄的算）
  const full = sw > 500 ? 305 : sw >= 414 ? 360 : sw >= 390 ? 338 : sw >= 360 ? 321 : 292;
  const room = full - COVER - 14 - 14 - 13 - 4;
  // 英文单词和数字不拆开，标点不放行首，按每个字母 0.62 个字宽估
  const lines = (t, size) => {
    let n = 1, x = 0;
    for (const k of t.match(/([\x21-\x7e]+|.)[，。、：；？！）》」”]*/g) || []) {
      const wide = [...k].reduce((a, ch) => a + (ch.charCodeAt(0) < 127 ? 0.62 : 1), 0);
      if (x + wide > room / size) { n++; x = 0; }
      x += wide;
    }
    return n;
  };
  // [条数, 字号, 行数]，从最想要的往下试
  const [n, size, limit] = [[most, 13, 2], [most, 12, 2], [2, 13, 3], [2, 12, 3]]
    .find(([n, z, l]) => items.slice(0, n).every((it) => lines(it.title, z) <= l)) || [1, 13, 5];
  return [items.slice(0, n), size, limit];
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

  const img = await getArt(lead, fam === "small" || fam === "medium" ? "s" : "m");

  if (fam === "small") {
    cover(w, lead, title, isStale(data.date) ? date : "", img, new Size(0, 0), true);
    return w;
  }
  if (fam === "medium") {
    const root = w.addStack();
    root.layoutHorizontally();
    cover(root, lead, title, "", img, new Size(COVER, 0), true);
    const b = root.addStack();
    b.layoutVertically();
    b.setPadding(14, 14, 14, 14);
    // 断更提示放在右边最上面，占掉一条新闻的位置，不压画面
    const stale = isStale(data.date);
    if (stale) {
      text(b, date, Font.semiboldSystemFont(11), C.sub, 1);
      b.addSpacer();
    }
    rows(b, ...side(data.items, stale ? 2 : 3));
    return w;
  }

  // large / extraLarge
  cover(w, lead, title, longDate(data.date) + (isStale(data.date) ? " 还没更新" : ""), img, new Size(0, 164));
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
