# Signal 项目说明

Signal 是中文 AI 与前沿科技简报。维护前阅读 [README](README.md)、[关注清单](watchlist.md)、[信源规则](sources.md)、[专题规范](specials.md)和[新模型卡规范](models.md)。

[项目仓库](https://github.com/y8553291-netizen/signal-brief) · [发布网站](https://y8553291-netizen.github.io/signal-brief/)

## 发刊与版式

- 东京时间（JST）每天 07:53 发早间一期，每天一页。历史期刊按日期合并显示。定时任务的提示词以 `tasks/morning.md` 为唯一版本，改提示词时先改这个文件再同步到定时任务，手动专题见 `tasks/special.md`。
- 历史搜索用 `data/search/`（每月一个文件，重建索引时自动生成），规则见 README「搜索」。
- 选条目（先问有什么用）、打分、字数、影响解读、怎么用和文案规则只写在 README，字段说明在 `add_issue.py` 开头；三圆点标志由大到小对应头条、重点新闻（`must`）、更多动态三档。
- 网页一天一页，从上往下三块：**头条**是封面，一整面当天分类色，墙上一件白色造型，下面是标题和正文；**重点新闻**在白纸上，每条上面一张小画面；**更多动态**和功能更新在再下面，用粗线分开。电脑（≥900px）的封面左字右图，更多动态左边选标题、右边看内容，窄屏逐条往下展开。配色、尺寸和动效的规则见 README「设计规则」。
- 封面造型写在 `art` 字段，发刊时从现成的图库里挑，不现画，怎么挑见 README「造型」。漏写或写错自动用中性的 `bowl`，不挡发刊。
- 首页不放往期，只留「看以前的简报」，点开是搜索页，每期一格（画面、日期和标题）。`watch` 照常写进数据，网页不显示。东京时间 9 点后还没有当天一期时，网页和两端小组件在日期旁标出未更新。
- `scan` 怎么填见 sources.md 规则 4，网页底部只显示数量。
- `updates` 按 Claude（含 Claude Code）、ChatGPT（含 Codex）和 Gemini（含 Gemini Notebook）分组，组和组内条目都按最新日期优先。子产品名用灰色小字，同组连续同一天只显示一次日期，比刊期早三天及以上的条目置灰。每行点开第一个官方来源。没有就不显示这一块。收什么见 watchlist.md「功能更新」。
- 新模型卡和专题挂在东京时间（JST）发布日或活动日。当天有专题时，专题就是封面，头条退到重点新闻第一条；头条说的就是新模型时，排名和会员要求直接放在封面上；其余情况是重点新闻上方的一张小封面。出卡和写专题的门槛见 models.md、specials.md。

分类与色值只在 `scripts/add_issue.py` 的 `CAT_STYLE` 里改，每类 4 个值。重建时写进 `data/index.json` 和 `data/latest.json`（后面多补 5 个值给没更新的旧版 Mac 小组件用），网页和两端小组件读取后覆盖各自内置的默认值（内置值只作离线兜底，改颜色时一起换）。封面底色和 `art/` 的图是配好的，不能单改。

| 分类 | 标签 | 纸上的字（浅色 / 深色模式） | 封面底色 |
|---|---|---|---|
| `model` | 模型 | `#1546e0` / `#8fb0ff` | `#1c45e4` |
| `policy` | 政策 | `#6a35d8` / `#c3a8ff` | `#6a36dc` |
| `product` | 产品 | `#00784a` / `#74d6a0` | `#107e49` |
| `biz` | 商业 | `#c93600` / `#ff9a6e` | `#d5370e` |
| `china` | 中国 | `#c9183f` / `#ff9aa6` | `#d51e3e` |
| `research` | 研究 | `#007392` / `#74cfe4` | `#107695` |

## 数据与小组件

- 收件箱不进仓库，也没有定时抓取，发刊时现抓（见 sources.md）。信源名单只在 `scripts/inbox_config.py` 里维护。
- 机会清单 `data/opportunities.json` 只通过 `scripts/opps.py` 改，早间任务每天对一遍，收什么见 watchlist.md「机会清单」。
- 通过 `scripts/add_issue.py` 写入原始期刊、专题或模型卡并重建索引。
- 网站由 GitHub Pages 直接从 `main` 分支根目录发布，每次推送自动构建。仓库里没有任何 GitHub Actions 工作流。数据格式有变动时同时核对校验脚本、网页、任务提示词和两端小组件。
- 造型的名字和含义只在 `add_issue.py` 的 `ART` 里登记，图在 `art/`，由 `art/make.py` 画（需要另装 Blender 的 Python 包，只在加造型或换颜色时用）。
- 改脚本后运行 `python3 -m unittest discover -s tests`（离线，不联网）。
- 两端小组件共用 `data/latest.json`、分类颜色和跳转规则。模型卡使用 `?d=日期&m=slug`，专题使用 `?d=日期&s=slug`。功能更新在网页显示。
- Scriptable 通过 `widget/loader.js` 获取已发布的 `widget/signal-widget.js`，加载器有改动时需重新安装。Übersicht 使用 `mac-widget/signal-widget.jsx`，按屏幕记住位置，按住 ⌥ 拖动后吸附到桌面小组件网格，并避开其他 Übersicht 小组件；最外层保留 `dan` 类名，最后一行保留 `signal-widget:end`。Mac 上用 `mac-widget/update.sh` 更新（命令见 README），脚本要兼容 macOS 自带的 bash 3.2 和 BSD 命令。
- 任务提交使用 `git -c user.name="Signal Bot" -c user.email="noreply@github.com"`。发刊和专题只暂存 `data/`。
