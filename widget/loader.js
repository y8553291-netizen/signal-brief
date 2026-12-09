// Signal · 小组件加载器（Scriptable）
// 将本文件粘贴到 Scriptable 新脚本，并在小组件设置中选中该脚本。
// 刷新时加载已发布的小组件代码，离线时使用缓存。

const CODE_URL = "https://y8553291-netizen.github.io/signal-brief/widget/signal-widget.js";

const fm = FileManager.local();
const codePath = fm.joinPath(fm.documentsDirectory(), "signal-brief-widget-code.js");

let code = null;
try {
  const req = new Request(CODE_URL + "?t=" + Date.now());
  req.timeoutInterval = 10;
  const fetched = await req.loadString();
  if (!fetched.includes("Script.setWidget")) throw new Error("unexpected content");
  fm.writeString(codePath, fetched);
  code = fetched;
} catch (e) {
  if (fm.fileExists(codePath)) code = fm.readString(codePath);
}

if (code) {
  await eval("(async () => {\n" + code + "\n})()");
} else {
  const w = new ListWidget();
  const t = w.addText("Signal：联网后会自动显示");
  t.font = Font.systemFont(13);
  if (config.runsInWidget) Script.setWidget(w);
  else await w.presentMedium();
  Script.complete();
}
