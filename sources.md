# 信源规则

关注什么、各层门槛、中国区消息和不看的规则，以 `watchlist.md` 为准；这份文件只管**去哪里找**和**哪些能当出处**。
每期先读收件箱，再用搜索核实、补背景、查漏；实际检查过的来源记进当期的 `scan` 字段，网页底部会公开显示。

## 一、收件箱（发刊时现抓）

早间任务运行 `python3 scripts/inbox_view.py`，它现抓全部信源（约 1 分钟），合并最近 48 小时的候选，结果只放在临时目录 `/tmp/signal-inbox/`，不进仓库。30 分钟内再次运行会复用这份结果，`--fresh` 强制重抓。不要直接读 JSON。

信源名单只在 `scripts/inbox_config.py` 里维护，`python3 scripts/fetch_inbox.py --list` 列出每个源的层级、能否当出处和名称。来源分五层：

| 层 | 是什么 | 能否当出处 |
|---|---|---|
| 1 官方一手 | 公司官网、官方博客和新闻稿、产品更新日志、政府和考试机构公告 | 能 |
| 2 官方社交账号 | 公司官方 X 账号 | 官方原帖能；不日常搜索，只在核实某条线索时查 |
| 3 主流媒体 | 科技媒体的 AI、机器人、交通、芯片栏目，苹果媒体，发射日程 | 能（写明媒体名）；苹果爆料按传闻处理；发射日程只用于日程 |
| 4 AI 与教育 / 留学 | 教育和留学行业媒体 | 能 |
| 5 查漏线索 | Techmeme、Hacker News、Hugging Face 每日论文、AI News Radar、Follow Builders、Google 新闻 | **不能**，只用来发现事件 |

AI HOT（aihot.news）不接：它的使用规则不允许公开镜像；也不收 AI News Radar 里来自 AI HOT 的条目。

产品更新日志（Claude 发布说明、Claude Code 更新日志、ChatGPT 与 Codex 更新日志、OpenAI API 更新日志）的条目单独列在「功能更新候选」一节，不混进按对象分的组里。怎么挑见 `watchlist.md` 的「功能更新」。

每条候选带三个程序按关键词打的提示标记，**只供参考，取舍按 `watchlist.md` 判断**：【传闻类来源】【融资/人事/股价】【中国区】。时间前面的 `~` 表示来源没给发布时间。

## 二、搜索补漏（收件箱够不到的）

收件箱里已经有的不要再搜一遍。检索方式：优先用 `site:域名` 加关键词查最近 24 小时；能直接打开的官方页面就直接打开。

| 要查什么 | 怎么查 |
|---|---|
| ChatGPT 发布说明（也是功能更新的来源） | 用 WebFetch 打开一次 [ChatGPT 发布说明](https://help.openai.com/en/articles/6825453-chatgpt-release-notes)，读最近 3 天的条目。打不开就搜一次 `ChatGPT release notes`，不反复尝试 |
| AI 公司的教育产品公告 | ChatGPT Edu、Claude for Education、Gemini for Education 等 |
| 中国公司动态（只为核实「质的突破」） | DeepSeek、通义 / Qwen、月之暗面 Kimi、智谱、字节豆包的官网；机器之心、36氪、晚点 LatePost、财新 |
| 日程 | 苹果发布会和 WWDC、英伟达 GTC、OpenAI DevDay、Google I/O 等，有确定日期的写进 `watch` |
| 付费墙媒体 | Reuters、Bloomberg、Financial Times、The Information：读不到全文时只用标题和其他媒体的转述，正文里写明据某某报道 |

新模型的排名查 Artificial Analysis（见 `models.md`），不在这里。

## 规则

1. 每条新闻至少要有一个官方一手或主流媒体来源（收件箱里标 `[一手]` 的，或搜索找到的原文）。
2. 只在个人 X 账号或论坛出现、没有得到确认的消息，以及苹果的爆料类消息（供应链、分析师、代码挖掘、预测）：标题前加「传闻：」，分数不超过 5，不能做头条。
3. 不能单独作为出处：收件箱里标 `[线索]` 的全部，以及 Wikipedia、SEO 汇总站、AI 工具目录站、没有署名的聚合号。发现事件后必须回到原文找确认，`sources` 里写原文链接。
4. 当期的 `scan` 字段：
   - `checked`：运行 `python3 scripts/inbox_view.py --checked`，把输出的来源名数组整个放进去（本次成功读取的源），再加上这一期用搜索实际检查过的来源名称。抓取失败的源不会出现在名单里，不要手动补上。
   - `candidates`：`inbox_view.py` 输出末尾给出的「列出候选条数」，加上搜索额外看过的条数。
5. `inbox_view.py` 开头的「⚠」列出这次没抓到的源。受影响的部分用搜索补全，并在最终回复里提一句。
