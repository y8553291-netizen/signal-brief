# Signal 项目说明

Signal 是中文 AI 与前沿科技简报。维护前阅读 [README](README.md)、[关注清单](watchlist.md)、[信源规则](sources.md)、[专题规范](specials.md)和[新模型卡规范](models.md)。

[项目仓库](https://github.com/y8553291-netizen/signal-brief) · [发布网站](https://y8553291-netizen.github.io/signal-brief/)

## 发刊与版式

- 东京时间（JST）每天 07:53 发早间一期，每天一页。历史期刊按日期合并显示。定时任务的提示词以 `tasks/morning.md` 为唯一版本，改提示词时先改这个文件再同步到定时任务，手动专题见 `tasks/special.md`。
- 每期 1 条头条（`lead`）、最多 3 条必看（`must`），其余入选条目为更多动态（`brief`），通常共 8–10 条。少于 8 条时先从 4–5 分候选补足，确实不够要在 `short` 写明原因（`add_issue.py` 校验），不拿 3 分及以下凑数。按 README 打分。`headline` ≤20 字、`title` ≤30 字、`body` ≤150 字，由 `add_issue.py` 校验。三圆点标志按蓝、紫、橙由大到小对应三档。头条和必看中经过别的环节才起作用的新闻，或新模型、重大能力更新，可写 `impact`（影响解读，两类合计每期 0–2 条，≤80 字，规则见 README），只在网页卡片里显示。文字按 README「文案规则」写。
- 网页采用浅灰底、白卡、系统字体和分类色块，尺寸只用 `index.html` 开头的设计变量（见 README「设计规则」）。宽屏（≥1200px）并排展示主栏和更多动态、接下来、往期，窄屏使用单列。东京时间 9 点后还没有当天一期时，网页和两端小组件在日期旁标出未更新。
- `scan.checked` 记录当次抓取成功及补查实际检查过的来源，`scan.candidates` 记录实际看过的候选数。网页底部只显示数量。
- `updates` 使用主栏「今日必看」下方的无强调色白卡。按 Claude（含 Claude Code）和 ChatGPT（含 Codex）分组，组和组内条目都按最新日期优先。子产品名用灰色小字，同组连续同一天只显示一次日期，比刊期早三天及以上的条目置灰。每行点开第一个官方来源。只收可直接感知的变化，最多 8 条，每条 `product` 最多 14 字、`text` 最多 60 字，带至少 1 个官方来源，`date` 可省略。空列表隐藏整卡，已作为新闻报道的变化不重复列入。
- 新模型按 Arena 文本榜（真人盲测）的模型级名次进 Top 5 才出卡，并列同名次。卡放在东京时间（JST）发布日的顶部，排在专题之前，展示名次、可用入口和门槛。按规范回查最近 7 天尚未出卡的模型。
- 同一场已结束的发布会有至少 3 项值得报道的发布时，写一份专题，挂在活动日顶部。专题中的发布不再拆成新闻。运行期间只写已公布的内容，绝不等待或轮询正在进行的事件。把后续关注事项记入 `watch`。
- 昨日缺刊时，将本期采集窗口放宽到 48 小时，合并补报遗漏内容。

分类与色值只在 `scripts/add_issue.py` 的 `CAT_STYLE` 里改。重建时写进 `data/index.json` 和 `data/latest.json`，网页和两端小组件读取后覆盖各自内置的默认值（内置值只作离线兜底）。

| 分类 | 标签 | 浅色 | 深色 |
|---|---|---|---|
| `model` | 模型 | `#0071e3` | `#2997ff` |
| `policy` | 政策 | `#8944ab` | `#bf5af2` |
| `product` | 产品 | `#1a8a4a` | `#30d158` |
| `biz` | 商业 | `#d45a00` | `#ff9f0a` |
| `china` | 中国 | `#d70015` | `#ff453a` |
| `research` | 研究 | `#00809a` | `#40c8e0` |

## 数据与小组件

- 收件箱不进仓库，也没有定时抓取：早间任务运行 `scripts/inbox_view.py` 时现抓全部信源（约 1 分钟），结果放在 `/tmp/signal-inbox/`，再按信源规则搜索补漏。信源名单只在 `scripts/inbox_config.py` 里维护。
- 通过 `scripts/add_issue.py` 写入原始期刊、专题或模型卡并重建索引。
- 网站由 GitHub Pages 直接从 `main` 分支根目录发布，每次推送自动构建。仓库里没有任何 GitHub Actions 工作流。数据格式有变动时同时核对校验脚本、网页、任务提示词和两端小组件。
- 改脚本后运行 `python3 -m unittest discover -s tests`（离线，不联网）。
- 两端小组件共用 `data/latest.json`、分类颜色和跳转规则。模型卡使用 `?d=日期&m=slug`，专题使用 `?d=日期&s=slug`。功能更新在网页显示。
- Scriptable 通过 `widget/loader.js` 获取已发布的 `widget/signal-widget.js`，加载器有改动时需重新安装。Übersicht 使用 `mac-widget/signal-widget.jsx`，按屏幕记住位置，按住 ⌥ 拖动后吸附到桌面小组件网格。
- 任务提交使用 `git -c user.name="Signal Bot" -c user.email="noreply@github.com"`。发刊和专题只暂存 `data/`。
