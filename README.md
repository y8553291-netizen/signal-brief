# Signal

Signal 每天东京时间（JST） 07:50 选编一期 AI 与前沿科技要闻。Claude 定时任务采集、核实并写入数据，GitHub Pages 发布网页和小组件数据。

[项目仓库](https://github.com/y8553291-netizen/signal-brief) · [Signal 网页](https://y8553291-netizen.github.io/signal-brief/)

## 文件

| 路径 | 用途 |
|---|---|
| `index.html` | 简报网页 |
| `data/issues/` | 单期原始数据 |
| `data/index.json`、`data/days/`、`data/latest.json` | 日期索引、每日页面数据和小组件数据，由脚本重建 |
| `data/metrics/` | 发刊时生成的每日质量指标和高共识事件取舍记录 |
| `scripts/add_issue.py` | 校验、写入及重建索引 |
| `scripts/fetch_inbox.py`、`scripts/inbox_config.py` | 定时抓取与信源配置 |
| `scripts/inbox_view.py` | 按关注清单展示收件箱、共识事件和功能更新候选 |
| `scripts/metrics.py`、`scripts/weekly_review.py` | 每日指标和每周信源复盘 |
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
