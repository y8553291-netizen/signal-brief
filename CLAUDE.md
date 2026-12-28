# Signal 项目说明

Signal 是中文 AI 与前沿科技简报。维护前阅读 [README](README.md)、[关注清单](watchlist.md)、[信源规则](sources.md)、[专题规范](specials.md)和[新模型卡规范](models.md)。

[项目仓库](https://github.com/y8553291-netizen/signal-brief) · [发布网站](https://y8553291-netizen.github.io/signal-brief/)

## 发刊与版式

- 东京时间（JST）每天 07:53 发早间一期，每天一页。历史期刊按日期合并显示。定时任务的提示词以 `tasks/morning.md` 为唯一版本，改提示词时先改这个文件再同步到定时任务，手动专题见 `tasks/special.md`。
- 历史搜索用 `data/search/`（每月一个文件，重建索引时自动生成），规则见 README「搜索」。
- 选条目（先问有什么用）、打分、字数、影响解读、怎么用和文案规则只写在 README，字段说明在 `add_issue.py` 开头；三圆点标志按蓝、紫、橙由大到小对应头条、必看、更多动态三档。
- 网页采用浅灰底、白卡、系统字体和分类色块，尺寸只用 `index.html` 开头的设计变量（见 README「设计规则」）。宽屏（≥1200px）并排展示主栏和更多动态、接下来、往期，窄屏使用单列。东京时间 9 点后还没有当天一期时，网页和两端小组件在日期旁标出未更新。
- `scan` 怎么填见 sources.md 规则 4，网页底部只显示数量。
- `updates` 使用主栏「今日必看」下方的无强调色白卡。按 Claude（含 Claude Code）、ChatGPT（含 Codex）和 Gemini（含 Gemini Notebook）分组，组和组内条目都按最新日期优先。子产品名用灰色小字，同组连续同一天只显示一次日期，比刊期早三天及以上的条目置灰。每行点开第一个官方来源。空列表隐藏整卡。收什么见 watchlist.md「功能更新」。
- 新模型卡放在东京时间（JST）发布日的顶部，排在专题之前；专题挂在活动日顶部。出卡和写专题的门槛见 models.md、specials.md。

分类与色值只在 `scripts/add_issue.py` 的 `CAT_STYLE` 里改。重建时写进 `data/index.json` 和 `data/latest.json`，网页和两端小组件读取后覆盖各自内置的默认值（内置值只作离线兜底）。放白字的色块在深浅色模式都用「浅色」那列，「深色」那列只给深色模式的圆点和文字。

| 分类 | 标签 | 浅色 | 深色 |
|---|---|---|---|
| `model` | 模型 | `#0071e3` | `#2997ff` |
| `policy` | 政策 | `#8944ab` | `#bf5af2` |
| `product` | 产品 | `#1a8a4a` | `#30d158` |
| `biz` | 商业 | `#d45a00` | `#ff9f0a` |
| `china` | 中国 | `#d70015` | `#ff453a` |
| `research` | 研究 | `#00809a` | `#40c8e0` |

## 数据与小组件

- 收件箱不进仓库，也没有定时抓取，发刊时现抓（见 sources.md）。信源名单只在 `scripts/inbox_config.py` 里维护。
- 机会清单 `data/opportunities.json` 只通过 `scripts/opps.py` 改，早间任务每天对一遍，收什么见 watchlist.md「机会清单」。
- 通过 `scripts/add_issue.py` 写入原始期刊、专题或模型卡并重建索引。
- 网站由 GitHub Pages 直接从 `main` 分支根目录发布，每次推送自动构建。仓库里没有任何 GitHub Actions 工作流。数据格式有变动时同时核对校验脚本、网页、任务提示词和两端小组件。
- 改脚本后运行 `python3 -m unittest discover -s tests`（离线，不联网）。
- 两端小组件共用 `data/latest.json`、分类颜色和跳转规则。模型卡使用 `?d=日期&m=slug`，专题使用 `?d=日期&s=slug`。功能更新在网页显示。
- Scriptable 通过 `widget/loader.js` 获取已发布的 `widget/signal-widget.js`，加载器有改动时需重新安装。Übersicht 使用 `mac-widget/signal-widget.jsx`，按屏幕记住位置，按住 ⌥ 拖动后吸附到桌面小组件网格，并避开其他 Übersicht 小组件；最外层保留 `dan` 类名，最后一行保留 `signal-widget:end`。Mac 上用 `mac-widget/update.sh` 更新（命令见 README），脚本要兼容 macOS 自带的 bash 3.2 和 BSD 命令。
- 任务提交使用 `git -c user.name="Signal Bot" -c user.email="noreply@github.com"`。发刊和专题只暂存 `data/`。
