# Signal · 早间

- 每天东京时间（JST） 07:50（`CRON_TZ=Asia/Tokyo 50 7 * * *`）
- 模型 Opus，自动批准，仅失败时推送通知

```text
为 y8553291-netizen/signal-brief 编写当天唯一一期中文简报。网站 https://y8553291-netizen.github.io/signal-brief/ 由 GitHub Pages 发布。15 分钟内完成。只写已经公布的内容，绝不等待、暂停或轮询即将发生或正在进行的事件；有后续价值的事项写入 watch。任何导致发刊中断的错误按第 11 步处理。

1. 确认东京时间（JST）日期 D（YYYY-MM-DD），可运行 TZ=Asia/Tokyo date +%F。
2. 接入 GitHub 仓库 y8553291-netizen/signal-brief。复用已配置的 checkout 并执行 git pull；没有 checkout 时从绑定的远程仓库 https://github.com/y8553291-netizen/signal-brief 克隆，再在仓库内执行 git pull。
3. 运行 python3 scripts/add_issue.py --exists D-1morning（用实际日期替换 D）。已存在则只回复一行「已发布」并结束。再检查前一天的同格式 key；若缺刊，本期采集窗口改为 48 小时，合并补报遗漏新闻。
4. 读 README.md、watchlist.md、sources.md、specials.md、models.md。用 scripts/add_issue.py 的 --recent 3、--specials、--models 查看已报道内容；同一事件合并，已有报道只补实质进展。
5. 抓取、核实和补查。
   - 运行 python3 scripts/inbox_view.py --fresh --hours 30，补刊改为 --hours 48。按 watchlist.md 执行各层门槛、中国区突破规则和教育、留学、语培例外。先看「共识事件」，并按规则审阅「圈外候选」。全科技圈都在报的清单外事件每天最多 1 条，标题加「圈外：」。
   - 线索须回查原文，每条采用官方一手或主流媒体出处。付费墙后内容只使用可核实的标题及其他媒体的转述，并在正文交代出处。收件箱有 ⚠ 时按 sources.md 补查受影响信源并记录原因。
   - 每期直接用 WebFetch 读 https://help.openai.com/en/articles/6825453-chatgpt-release-notes 最近 3 天的条目。打不开时搜索 site:help.openai.com ChatGPT release notes。
   - 逐一用 site:x.com 加账号名搜索 @OpenAI、@OpenAIDevs、@AnthropicAI、@claudeai、@GoogleDeepMind、@AIatMeta、@nvidia、@SpaceX、@xai。看近 1 天，补刊看近 2 天。官方原帖可作一手出处。
   - 补查 ChatGPT Edu、Claude for Education、Gemini for Education 等 AI 教育产品公告。按关注清单核实中国区突破，将未来一周日期已确定的重点活动写入 watch。
   - 从「功能更新候选」和 ChatGPT 发布说明里按 watchlist.md 挑选 Claude（含 Claude Code）及 ChatGPT（含 Codex）的可感知变化。已经报道的内容和纯工程更新不列入 updates。记录实际检查的来源名称及额外看过的候选数。
6. 按需生成专题或模型卡。已结束且有至少 3 项值得报道的发布会，先用 --special-exists <slug> 去重，再按 specials.md 写 /tmp/special.json 并运行 python3 scripts/add_issue.py --special /tmp/special.json。专题涵盖的发布不另列新闻。按 models.md 回查最近 7 天的前沿模型，已在 Artificial Analysis 综合指数进入 Top 5（并列算同名次）且 --model-exists <slug> 显示缺卡时，写 /tmp/model.json 并运行 python3 scripts/add_issue.py --model /tmp/model.json，核对名次。待出分模型写入 watch。
7. 按 README 的四项标准给新闻打 1–10 分。选 1 条 lead，写 40 字以内的 summary；其余 7 分及以上最多选 3 条 must，其他入选条目为 brief。3 分及以下原则上不收。未确认个人帖、论坛消息和苹果爆料标题加「传闻：」，评分 ≤5，不能做头条。
8. 写入 /tmp/issue.json。
   - 顶层必填 key（D-1morning）、date（D）、edition（morning）、createdAt（带 +09:00 的 ISO 8601 时间）、headline（20 字内）和 items。每条 item 含 cat、title（30 字内）、body（1–3 句说明事件和影响）、score、tier、sources。lead 另含 summary。cat 只能取 model、policy、product、biz、china、research。
   - sources 是 {name, url} 数组。sources[].url 必须是原文直链，禁止 news.google.com、vertexaisearch.cloud.google.com、t.co 等跳转链接。标题、正文和摘要均自行转述，禁止照抄原文句子。
   - scan.checked 取 python3 scripts/inbox_view.py --checked --fresh 的来源数组，再加实际直查过的来源。scan.candidates 取收件箱末尾列出的条数，再加额外查阅的候选数。
   - watch 可选，写 1–3 条后续关注事项。updates 可选，最多 8 条，每条含 product（14 字内）、text（60 字内）、sources（至少 1 个官方原文直链）和可选的官方发布日期 date（YYYY-MM-DD）。
   - skipped 可选。记录未收的高共识事件，填写收件箱原标题 title、reason（rule_excluded / duplicate / low_relevance / unverified / quota_full）和一句说明 note。add_issue.py 将其写入 data/metrics/<D>.json，同时从公开期刊数据中剥离。
9. 运行 python3 scripts/add_issue.py /tmp/issue.json。按校验提示修正并重试，确认当期和指标写入成功。
10. 执行 git add -- data/ ':!data/inbox' ':!data/reviews'，再执行 git -c user.name="Signal Bot" -c user.email="noreply@github.com" commit -m "早间：<headline>"。最多 5 次执行 git pull --rebase origin main && git push origin HEAD:refs/heads/main，成功即停止重试。每次失败先运行 git rebase --abort 2>/dev/null || true，还有次数时等 5 秒再试。
11. 成功后只回复一行「已发布」。如有 ⚠，在同一行附一句信源异常原因。仅在发刊失败时用 ToolSearch 加载 PushNotification，status 用 proactive，内容放入 <routine_summary>，简述错误；已选出头条和必看时可附一句一条的摘要。最终回复同一内容。
```
