# Signal

Signal 每天东京时间（JST） 07:53 选编一期 AI 与前沿科技要闻。Claude 定时任务现抓信源、核实并写入数据，GitHub Pages 从 `main` 发布网页和小组件数据。

[项目仓库](https://github.com/y8553291-netizen/signal-brief) · [Signal 网页](https://y8553291-netizen.github.io/signal-brief/)

## 文件

| 路径 | 用途 |
|---|---|
| `index.html` | 简报网页 |
| `data/issues/` | 单期原始数据 |
| `data/index.json`、`data/days/`、`data/latest.json` | 日期索引、每日页面数据和小组件数据，由脚本重建 |
| `scripts/add_issue.py` | 校验、写入及重建索引 |
| `scripts/fetch_inbox.py`、`scripts/inbox_config.py` | 抓取逻辑与信源名单（`--list` 查看全部源） |
| `scripts/inbox_view.py` | 现抓收件箱，按关注清单展示共识事件、各层候选和功能更新候选 |
| `scripts/consensus.py` | 把多家来源报道的同一件事合并成事件，数独立来源 |
| `tasks/morning.md`、`tasks/special.md` | 早间定时任务和手动专题任务的提示词 |
| `tests/` | 离线测试：`python3 -m unittest discover -s tests` |
| `watchlist.md`、`sources.md` | 关注清单、采集门槛和出处规则 |
| `specials.md`、`models.md` | 发布会专题和新模型卡规范 |
| `widget/loader.js`、`widget/signal-widget.js` | Scriptable 加载器和小组件 |
| `mac-widget/signal-widget.jsx` | Übersicht macOS 桌面小组件 |

## 重要度打分

每条新闻综合四项标准打 1–10 分。

1. **影响面**。影响多少人、机构或产品，是否会改变行业格局。
2. **新颖度**。首次发布和实质进展优先于跟进报道和评论。
3. **确定性**。优先采用官方公告和多家独立主流媒体的确认。
4. **与关注领域的相关度**。重点关注 Claude、ChatGPT 等主力 AI 工具的更新，AI 与教育、语言学习与留学政策，以及关注清单中的核心前沿科技动态。

每期选 1 条头条（`lead`）。其余 7 分及以上的条目最多选 3 条必看（`must`），其余入选条目放入更多动态（`brief`，通常为 4–6 分）。3 分及以下原则上不收。

每期通常 8–10 条（含头条和必看），下限 8 条。不足 8 条时，先从 4–5 分的候选里补足；当天专题已涵盖主要发布、或 4 分以上候选确实不够时，可以少于 8 条，但要在 `short` 字段用一句话写明原因（`add_issue.py` 校验，网页不显示）。不收 3 分及以下的条目凑数。

下限的依据：12 月 3–11 日共 9 期，每期 8–10 条（中位数 9），最少的一期 8 条在周一；每期看过的候选有 140–230 条，5 分以上的条目每期都有 8 条以上。
