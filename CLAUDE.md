# Signal 项目说明

Signal 是中文 AI 与前沿科技简报。维护前阅读 [README](README.md)、[关注清单](watchlist.md)、[信源规则](sources.md)、[专题规范](specials.md)和[新模型卡规范](models.md)。

[项目仓库](https://github.com/y8553291-netizen/signal-brief) · [发布网站](https://y8553291-netizen.github.io/signal-brief/)

## 发刊与版式

- 东京时间（JST）每天 07:53 发早间一期，每天一页。历史期刊按日期合并显示。定时任务的提示词以 `tasks/morning.md` 为唯一版本，改提示词时先改这个文件再同步到定时任务，手动专题见 `tasks/special.md`。
- 每期 1 条头条（`lead`）、最多 3 条必看（`must`），其余入选条目为更多动态（`brief`）。按 README 打分。三圆点标志按蓝、紫、橙由大到小对应三档。
- 网页采用浅灰底、白卡、系统字体和分类色块。宽屏（≥1200px）并排展示主栏和更多动态、接下来、往期，窄屏使用单列。浏览器按设备记录「上次打开后新增」。
- `scan.checked` 记录当次抓取成功及补查实际检查过的来源，`scan.candidates` 记录实际看过的候选数。两项在网页底部公开。
- `updates` 使用主栏「今日必看」下方的无强调色白卡。按 Claude（含 Claude Code）和 ChatGPT（含 Codex）分组，组和组内条目都按最新日期优先。子产品名用灰色小字，同组连续同一天只显示一次日期，比刊期早三天及以上的条目置灰。每行点开第一个官方来源。只收可直接感知的变化，最多 8 条，每条 `product` 最多 14 字、`text` 最多 60 字，带至少 1 个官方来源，`date` 可省略。空列表隐藏整卡，已作为新闻报道的变化不重复列入。
- 新模型按 Artificial Analysis 综合指数的模型级名次进 Top 5 才出卡，并列同名次。卡放在东京时间（JST）发布日的顶部，排在专题之前，展示名次、可用入口和门槛。按规范回查最近 7 天尚未出卡的模型。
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

- GitHub Actions 每 3 小时写入 `data/inbox/`。早间任务用 `scripts/inbox_view.py --fresh` 读取临时快照，并按信源规则直查 ChatGPT 发布说明、公司官方 X 账号及教育产品公告。
- 通过 `scripts/add_issue.py` 写入原始期刊、专题或模型卡并重建索引。发刊同时写入 `data/metrics/<date>.json`，可选的 `skipped` 记录只存入指标文件。周六东京时间（JST） 13:30，`scripts/weekly_review.py` 生成质量记分卡、第一层关注对象覆盖表和未收事件分析。
- 网站由 GitHub Pages 直接从 `main` 分支根目录发布，每次推送自动构建，不需要额外工作流。数据格式有变动时同时核对校验脚本、网页、任务提示词和两端小组件。
- 两端小组件共用 `data/latest.json`、分类颜色和跳转规则。模型卡使用 `?d=日期&m=slug`，专题使用 `?d=日期&s=slug`。功能更新在网页显示。
- Scriptable 通过 `widget/loader.js` 获取已发布的 `widget/signal-widget.js`，加载器有改动时需重新安装。Übersicht 使用 `mac-widget/signal-widget.jsx`，按屏幕记住位置，按住 ⌥ 拖动后吸附到桌面小组件网格。
- 任务提交使用 `git -c user.name="Signal Bot" -c user.email="noreply@github.com"`。发刊和专题只暂存发布数据，收件箱和复盘分别由对应工作流维护。
