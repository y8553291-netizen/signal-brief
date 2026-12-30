# Signal 项目说明

Signal 是中文 AI 与前沿科技简报。维护前阅读 [README](README.md)、[关注清单](watchlist.md)、[信源规则](sources.md)、[专题规范](specials.md)和[新模型卡规范](models.md)。

[项目仓库](https://github.com/y8553291-netizen/signal-brief) · [发布网站](https://y8553291-netizen.github.io/signal-brief/)

## 发刊与版式

- 东京时间（JST）每天 07:53 发早间一期，每天一页。历史期刊按日期合并显示。定时任务的提示词以 `tasks/morning.md` 为唯一版本，改提示词时先改这个文件再同步到定时任务，手动专题见 `tasks/special.md`。
- 历史搜索用 `data/search/`（每月一个文件，重建索引时自动生成），规则见 README「搜索」。
- 选条目（先问有什么用）、打分、字数、影响解读、怎么用和文案规则只写在 README，字段说明在 `add_issue.py` 开头；三圆点标志由大到小对应头条、重点新闻（`must`）、更多动态三档。
- 网页一天一页，从上往下三块：**头条**的标题和正文放在一整片当天分类色上（封面）；**重点新闻**排在压上来的白纸上；**更多动态**和功能更新在再下面的灰底上。电脑（≥900px）的更多动态左边选标题、右边看内容，窄屏逐条往下展开。配色、尺寸和动效的规则见 README「设计规则」。
- 首页不放往期，只留「看以前的简报」，点开是搜索页，每期一张小封面。`watch` 照常写进数据，网页不显示。东京时间 9 点后还没有当天一期时，网页和两端小组件在日期旁标出未更新。
- `scan` 怎么填见 sources.md 规则 4，网页底部只显示数量。
- `updates` 按 Claude（含 Claude Code）、ChatGPT（含 Codex）和 Gemini（含 Gemini Notebook）分组，组和组内条目都按最新日期优先。子产品名用灰色小字，同组连续同一天只显示一次日期，比刊期早三天及以上的条目置灰。每行点开第一个官方来源。没有就不显示这一块。收什么见 watchlist.md「功能更新」。
- 新模型卡和专题挂在东京时间（JST）发布日或活动日。当天有专题时，专题就是封面，头条退到白纸第一条；头条说的就是新模型时，排名和会员要求直接放在封面上；其余情况是白纸最上面的一张小封面。出卡和写专题的门槛见 models.md、specials.md。

分类与色值只在 `scripts/add_issue.py` 的 `CAT_STYLE` 里改，每类 9 个值。重建时写进 `data/index.json` 和 `data/latest.json`，网页和两端小组件读取后覆盖各自内置的默认值（内置值只作离线兜底，改颜色时一起换）。下表是常用的几列，完整的看 `CAT_STYLE`。

| 分类 | 标签 | 纸上的字（浅色 / 深色模式） | 封面渐变 | 小标签（底 / 字） |
|---|---|---|---|---|
| `model` | 模型 | `#2a55f3` / `#a6baff` | `#0042d6` → `#2a55f3` → `#5097ff` | `#bfd7fe` / `#0b3880` |
| `policy` | 政策 | `#6f38da` / `#c9b0ff` | `#5019c0` → `#6f38da` → `#ac77fa` | `#dcccfe` / `#482776` |
| `product` | 产品 | `#007a45` / `#7fdca2` | `#006b45` → `#008048` → `#35bd6d` | `#ace6c1` / `#024a29` |
| `biz` | 商业 | `#bf4400` / `#ffb27a` | `#bb3300` → `#cc4a00` → `#f49329` | `#ffca9d` / `#5b3101` |
| `china` | 中国 | `#c91a3c` / `#ff9da6` | `#a30035` → `#d01c3f` → `#f66e60` | `#fec5c7` / `#721025` |
| `research` | 研究 | `#007392` / `#6fd6e8` | `#00678c` → `#007a99` → `#24bfc8` | `#a7e1ee` / `#024550` |

## 数据与小组件

- 收件箱不进仓库，也没有定时抓取，发刊时现抓（见 sources.md）。信源名单只在 `scripts/inbox_config.py` 里维护。
- 机会清单 `data/opportunities.json` 只通过 `scripts/opps.py` 改，早间任务每天对一遍，收什么见 watchlist.md「机会清单」。
- 通过 `scripts/add_issue.py` 写入原始期刊、专题或模型卡并重建索引。
- 网站由 GitHub Pages 直接从 `main` 分支根目录发布，每次推送自动构建。仓库里没有任何 GitHub Actions 工作流。数据格式有变动时同时核对校验脚本、网页、任务提示词和两端小组件。
- 改脚本后运行 `python3 -m unittest discover -s tests`（离线，不联网）。
- 两端小组件共用 `data/latest.json`、分类颜色和跳转规则。模型卡使用 `?d=日期&m=slug`，专题使用 `?d=日期&s=slug`。功能更新在网页显示。
- Scriptable 通过 `widget/loader.js` 获取已发布的 `widget/signal-widget.js`，加载器有改动时需重新安装。Übersicht 使用 `mac-widget/signal-widget.jsx`，按屏幕记住位置，按住 ⌥ 拖动后吸附到桌面小组件网格，并避开其他 Übersicht 小组件；最外层保留 `dan` 类名，最后一行保留 `signal-widget:end`。Mac 上用 `mac-widget/update.sh` 更新（命令见 README），脚本要兼容 macOS 自带的 bash 3.2 和 BSD 命令。
- 任务提交使用 `git -c user.name="Signal Bot" -c user.email="noreply@github.com"`。发刊和专题只暂存 `data/`。
