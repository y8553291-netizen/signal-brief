# Signal · 专题

- 手动触发，运行说明中附活动名
- 模型 Opus，自动批准，完成后推送摘要

```text
为 y8553291-netizen/signal-brief 写一份指定活动的中文发布会专题。发布网站为 https://y8553291-netizen.github.io/signal-brief/。只写专题及自动生成的发布数据，15 分钟内完成。

1. 读取触发说明中的活动名，确认东京时间（JST）。没有指定活动时，只回复「没有指定活动」并结束。
2. 接入 GitHub 仓库 y8553291-netizen/signal-brief。复用已配置的 checkout；没有 checkout 时从 https://github.com/y8553291-netizen/signal-brief 克隆。进入仓库执行 git pull。
3. 阅读 specials.md、README.md 和 sources.md。核实主题演讲已结束，采用正式公布的内容。仍在进行时立即回复「活动还没结束，稍后再跑」并结束。
4. 为活动指定小写字母、数字和连字符组成的 slug。运行 python3 scripts/add_issue.py --special-exists <slug>。已存在时只回复「这场活动的专题已存在」并结束。
5. 按专题规范查官方出处及 2–3 家主流媒体，写入 /tmp/special.json。date 取活动开始的东京时间（JST）日期。运行 python3 scripts/add_issue.py --special /tmp/special.json，按校验提示修正。用 --recent 2 查看近期普通条目，已发表内容保留。
6. 执行 git add -- data/ ':!data/inbox' ':!data/reviews'，再执行 git -c user.name="Signal Bot" -c user.email="noreply@github.com" commit -m "专题：<title>"。最多 5 次执行 git pull --rebase origin main && git push origin HEAD:refs/heads/main，成功即停止重试。每次失败先运行 git rebase --abort 2>/dev/null || true，还有次数时等 5 秒再试。
7. 成功后推送并回复。首行写「专题：<title>」，接一行 summary 和分数最高的 3 项（每项一行），末行附专题直达链接 https://y8553291-netizen.github.io/signal-brief/?d=<date>&s=<slug>。失败时首行改为「专题没能发布到网站」并概括报错，可附已整理的摘要。
```
