# Signal · 早间

- 每天东京时间（JST） 07:53（`CRON_TZ=Asia/Tokyo 53 7 * * *`），8 点前出刊
- 模型 Opus，自动批准，仅在发刊失败、机会清单里有机会当天开放或只剩 3 天以内时推送通知
- 本文件是提示词的唯一版本。修改时先改这里，再把下面代码块原样同步到定时任务。具体名单、网址和门槛写在规则文件里，提示词只引用，不复述。

```text
为 y8553291-netizen/signal-brief 编写当天唯一一期中文简报。网站 https://y8553291-netizen.github.io/signal-brief/ 由 GitHub Pages 从 main 发布。15 分钟内完成。只写已经公布的内容，绝不等待、暂停或轮询即将发生或正在进行的事件；日期已定的后续写入 watch，还要继续盯的写入 pending。任何导致发刊中断的错误按第 9 步处理。

1. 确认东京时间（JST）日期 D：TZ=Asia/Tokyo date +%F。
2. 接入仓库 y8553291-netizen/signal-brief：有 checkout 就 git pull，没有就从 https://github.com/y8553291-netizen/signal-brief 克隆。
3. 运行 python3 scripts/add_issue.py --exists D-1morning。已存在则只回复一行「已发布」并结束。再检查前一天的 key；缺刊时本期采集窗口改为 48 小时，合并补报。
4. 读 README.md、watchlist.md、sources.md。specials.md 和 models.md 只在要写专题或模型卡时再读。用 add_issue.py 的 --recent 3、--specials、--models 查看已报道内容；同一事件合并，已有报道只补实质进展。旧期只用来查重和跟进，写法不要照着学。昨天 watch 里已经到期的和 pending 里的事项查一下结果：有结果就按新闻打分，没查到就留在本期 pending，不要直接消失；过了两周还没动静的可以删掉。
5. 采集与核实，规则以 watchlist.md（收什么、各层门槛、中国区、圈外、功能更新）和 sources.md（去哪找、能否当出处、scan 怎么记）为准：
   - 运行 python3 scripts/inbox_view.py --hours 30（补刊 48）。它会现抓全部信源，约 1 分钟，把全部候选（约 800 条，每条一行）写进 /tmp/signal-inbox/list.txt。用 Read 从头到尾分段读完，每段约 250 行，不要跳过任何一组，也不要用关键词筛着看。通读后先自己归并出「几家在报同一件事」，再按门槛挑选。
   - 运行 python3 scripts/opps.py --due D 对一遍机会清单。列出来的先到官方页面核对日期和条件：开放当天当新闻写，其余写进 watch 第一条，带上截止日期和第一步；日期已公布或有变就用 --add 更新。新发现有申请窗口的机会也用 --add 加进去。
   - 按 sources.md 第二节做搜索补漏：能用上的 AI 学习教学工具和教学方法、出国机会、AI 教育产品公告、中国区突破核实、未来一周日程。开头有 ⚠ 时补查受影响信源。
   - 每条线索回查原文：python3 scripts/read.py 编号或网址 … 可并行读多篇，直接给原文。谷歌新闻的编号也能读，会自动换成原文地址。挑条目看事情大小，不因为某条打不开就放弃：按它列出的其他报道换一家读，还不行再用搜索或 WebFetch。读的时候顺便留意消息最初从哪来：是当事方自己公布，还是记者自己采访到，还是转述别家；有原件的把原件也打开。记下实际检查的来源和额外看过的候选数。
6. 按需生成专题或模型卡（规范见 specials.md、models.md）：已结束且有 ≥3 项值得报道的发布会，用 --special-exists 去重后写 /tmp/special.json 并运行 --special；回查最近 7 天进入 Arena 文本榜 Top 5 且 --model-exists 显示缺卡的模型，写 /tmp/model.json 并运行 --model。专题涵盖的发布不另列新闻，待上榜模型写入 pending。
7. 先按 README「先问有什么用」给候选归类，再打分选条目（1 条 lead、最多 3 条 must、其余 brief，通常共 5–8 条；能用上的和机会优先进必看，没有就不硬凑；不足 5 条写 short 说明原因），写 /tmp/issue.json。字段说明见 add_issue.py 文件开头：key=D-1morning、edition=morning、createdAt 带 +09:00，headline ≤20 字、title ≤30 字、lead 的 summary ≤40 字，body 头条和必看通常 100–140 字、更多动态 80–120 字，最多 150 字（英文和数字按半个字算，下同）；sources 用原文直链，禁止 news.google.com、vertexaisearch.cloud.google.com、t.co 等跳转链接；全部自行转述，不照抄原文。scan 按 sources.md 规则 4 填。每条按 README「可靠程度」标 level，需要时写 note；不看前文就读不懂的，按「前情」写 before；差距本身就是重点的一组数字，按「数据图」给头条或必看画 chart，多数日子没有。可选 watch（一般 1–3 条，每条一件事、≤60 字）、pending（继续盯的事，网页不显示）、updates（≤8 条）；头条和必看里经过别的环节才起作用的新闻，或新模型、重大能力更新，按 README「影响解读」写 impact（两类合计每期 0–2 条，≤80 字，没有合适的就不写）；能照着做的头条和必看按 README「怎么用」写 use（≤80 字，和 impact 二选一）；updates 里挑一两条写明能拿来做什么。头条和必看各写一个 art：运行 python3 scripts/add_issue.py --art 看现成造型的含义和最近用过的日期，按 README「造型」挑名字，只挑不画。这是公开网站，不写读者是谁、有什么打算。所有文字按 README「文案规则」写，目标是读起来像新华社、财新的正规消息，没看过这件事的人第一遍也能读懂。初稿写完，先放下原文，只看中文从头读一遍：要回头看才懂的句子重写，像聊天的句子改回书面语；宁可少写一个事实，也不把句子压短。改顺之后再拿每一条（含 before、note、chart、updates、impact 和 use）与刚读过的原文逐项对照：数字、主体、时间、适用范围（地区、订阅、是否测试版）、是已发生还是计划中；对不上的改掉，原文里没有的删掉，这一步放在最后，因为改句子时容易把事实改走样。运行 python3 scripts/add_issue.py /tmp/issue.json，按提示修正直到写入成功（「提醒：」开头的不挡发刊，顺手能改就改一次，不反复）。
8. git add -- data/，再 git -c user.name="Signal Bot" -c user.email="noreply@github.com" commit -m "早间：<headline>"。最多 5 次执行 git pull --rebase origin main && git push origin HEAD:refs/heads/main，成功即停；每次失败先 git rebase --abort 2>/dev/null || true，等 5 秒再试。
9. 成功后只回复一行「已发布」，有 ⚠ 时在同一行附一句信源异常原因。推送通知用 ToolSearch 加载 PushNotification，status 用 proactive，只在两种情况发。一是第 5 步的机会当天开放，或因截止前 3 天这一档被提醒：写名称、截止日期、第一步和官方链接，发刊成功后发。二是发刊失败：内容放入 <routine_summary>，简述错误；已选出头条和必看时可附一句一条的摘要。最终回复同一内容。
```
