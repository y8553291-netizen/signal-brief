# 关注清单

Signal 按本清单采集和打分。维护清单后，下一期采用更新后的规则。

## 第一层 · 重点关注对象

门槛低：有新消息基本都收，已报道过的事件出现实质新进展也收。打分时加权最多。

| 对象 | 从哪里抓 |
|---|---|
| Anthropic / Claude | 官网新闻页、Claude 发布说明（无订阅源，页面变动监测）；Claude Code 更新日志和每周摘要（官方文档站）；@AnthropicAI、@claudeai |
| OpenAI / ChatGPT | 官网订阅源 openai.com/news/rss.xml；ChatGPT 发布说明页（早间任务直接读）；ChatGPT 与 Codex 更新日志、OpenAI API 更新日志（页面抓取）；@OpenAI |
| Google / Gemini | deepmind.google/blog/rss.xml；blog.google 的 AI 栏目订阅源 |
| Meta / Muse 系列 | ai.meta.com/blog（无订阅源，页面变动监测）；@AIatMeta |
| 英伟达 | blogs.nvidia.com/feed；nvidianews.nvidia.com（页面变动监测）；@nvidia |
| 苹果 | Apple Newsroom 订阅源 apple.com/newsroom/rss-feed.rss；开发者版本发布订阅源（iOS / macOS 正式版和测试版）；MacRumors、9to5Mac（爆料按传闻规则处理） |
| SpaceX | 官网更新页（页面变动监测）；发射数据库 Launch Library（公开免费，约每小时 15 次请求）；@SpaceX |
| AI 与教育 | EdSurge、Inside Higher Ed、Times Higher Education、教育部；各 AI 公司的教育产品公告 |
| 留学与签证政策 | 各国留学生政策（英国毕业生签证期限、学签名额、存款和学费要求）；雅思考试改动（题型、机考、单科重考、院校认可分数）；QS 排名发布。来源：英国政府签证公告、雅思官方、ICEF Monitor、The PIE News（抓取前逐个验证） |
| 英语教学与语言培训行业 | 不带 AI 的那一半也看：新东方等培训机构的动向、多邻国等语言学习产品、雅思口语培训的新做法 |

### 功能更新

第一层重点工具中可直接感知的能力变化，单独展示。功能更新不打分、不分档。
- 更新范围为 Claude（含 Claude Code）和 ChatGPT（含 Codex）。Gemini 及其他产品的质变可按普通新闻收录，例如新模型进入 Artificial Analysis 综合指数前 5，或实现同类产品尚不具备的能力。
- 收：新功能、新模型能用了、用法或界面变了、价格额度可用范围变了，一句话说明实际可感知的变化。
- 不收：环境变量、配置项、API 和 SDK 参数、修 bug、性能和稳定性优化、内部重构、遥测，只给企业管理员或开发者集成用的设置。后端和工程细节一律不放。
- 来源（都是官方更新日志，进收件箱后在「功能更新候选」一节里单独列出）：Claude Code 更新日志、Claude Code 每周摘要、Claude 发布说明（Claude 应用）、ChatGPT 发布说明（收件箱抓不到，由早间任务直接读）、ChatGPT 与 Codex 更新日志、OpenAI API 更新日志。Gemini 等其他产品的更新日志不接。
- 已经当成新闻写过的大事（如新模型发布）不再重复写进功能更新。

## 第二层 · 雷达领域

只收多家独立来源报道的大事，每个领域每天最多一两条。独立来源门槛为一手来源加至少两家独立媒体，或至少三家独立媒体。

- AI 全行业（全球）：xAI、Mistral 等，以及第一层以外的海外 AI 公司
- 前沿科技：人形机器人、芯片、自动驾驶、脑机接口

判断共识的来源：Techmeme、The Verge、Ars Technica、AI News Radar、Google News 关键词搜索。

专业来源。题材较宽的订阅源只保留标题命中领域关键词的条目。
- 人形机器人：The Robot Report、IEEE Spectrum 机器人、TechCrunch 机器人（只留标题提到人形机器人和主要厂商的）
- 自动驾驶：Waymo 官方博客、Electrek、TechCrunch 交通、The Verge 交通（后三者只留自动驾驶相关的）
- 芯片：IEEE Spectrum 半导体（EE Times 对 GitHub 机房 IP 返回 403，已停用）
- 脑机接口：IEEE Spectrum 生物医学、STAT 神经科学（只留脑机接口相关的）；Neuralink 官网更新页是脚本渲染的，抓不到，由谷歌新闻关键词搜索覆盖

## 中国区消息的规则

主要关注全球主流动态。中国区消息（包括 DeepSeek、通义、Kimi、智谱、豆包等中国 AI，以及中国的机器人、芯片、自动驾驶）只在出现「质的突破」时才收，平时不提醒。

质的突破指：
- 中国模型在 Artificial Analysis 综合指数上排进前 5（和新模型卡同一把尺子）
- 中国芯片、机器人、自动驾驶在关键指标上追平或超过海外最强产品
- 全球第一次做到某件事

AI HOT 可用于发现此类突破，核实与引用按信源规则回查原文。

例外：以下三项照常关注中国区消息，不受上面的门槛限制：
- AI 与教育（教育部、中国教育报，以及中国学校和学生使用 AI 的政策和应用）
- 留学与签证政策（如教育部留学认证、中国留学服务相关政策）
- 英语教学与语言培训行业（中国机构和产品）

## 第三层 · 日程

一周内有确定日期的活动写进「接下来」。活动结束后按 `specials.md` 判断是否写专题。

- 苹果发布会、WWDC
- 英伟达 GTC
- SpaceX 的星舰试飞和重要发射（如载人、重型猎鹰或首次任务，例行星链发射不收）
- AI 公司发布会：OpenAI DevDay、Google I/O 等

## 圈外位

清单之外的事，门槛极高但不是零：大到全科技圈都在报（共识打分最高一档），不论领域都可以收。
每天最多 1 条，标「圈外」（写法：标题开头加「圈外：」，不改数据格式）。
发现圈外事件靠两类来源：Techmeme、Hacker News、AI News Radar 的编辑挑选，以及谷歌新闻的科技、科学两个头条栏目（关键词搜索都是清单内的，清单外的大事只能靠头条栏目发现）。程序在 `inbox_view.py` 的「圈外候选」一节里列出共识最高的几个；没有够格的就不收。

## 每周建议关注

每周六由 GitHub Actions 自动生成复盘报告（`data/reviews/<年>-W<周>.md`，生成器 `scripts/weekly_review.py`），包含信源状态、高共识未收事件和反复出现的新对象。

每周汇总一次，列出不在清单里、但值得考虑加入的对象，每条附一句与关注领域的关联。来源三类：

1. 圈外位出现过的
2. 多个独立编辑来源都选中的（Techmeme、Hacker News 首页等）
3. 已关注对象的「邻居」（供应商、合作方、竞争对手）

关注清单调整由维护者确认，清单外事件仍可按圈外位规则收录。

## 不看的

- 融资、人事变动、股价涨跌：不收。
- 例外：直接影响重点关注产品时照常收，比如被收购、停服、涨价、换掉负责的团队导致产品变化。
