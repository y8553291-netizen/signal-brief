"""收件箱的信源清单和打标规则。

watchlist.md 决定「关注什么」，这个文件决定「去哪儿抓、怎么贴标签」。
加一个源 = 在 SOURCES 里加一行；删一个源 = 删一行。这里是信源名单的唯一出处，文档不再逐个列源。

字段说明（SOURCES 里每一项）：
  id        唯一英文名，用在条目 id 和 source-status 里
  name      给人看的名字
  type      rss | gnews | page_links | list_blocks | release_notes | hn | hf_papers | launch_library
            | spacex_updates | ai_news_radar | follow_builders
            | changelog_update | changelog_chatgpt | changelog_codex   （产品更新日志，三种页面格式）
  url       地址（gnews 用 q 代替）
  tier      来源层级，沿用 sources.md 的五层：1 官方一手，3 主流媒体，4 AI 与教育，5 查漏
  role      primary = 条目链接就是原文，可以当出处；lead = 只是线索（聚合、中转、个人账号），出处要回到原文
  region    intl | cn（中国区消息只在「质的突破」时收，教育/留学/语培三项例外，见 watchlist.md）
  watch     这个源默认归到关注清单里的哪些对象
  layer     没有命中任何对象时的默认层：2 雷达领域，3 日程，0 清单外
  watch_requires  "ai" / "study"：只有标题或摘要里出现对应关键词，才贴上默认的 watch
  default_topics  这个源的题材完全对口时，所有条目直接贴上这些雷达领域标签（如 ["自动驾驶"]）
  keep_only_tagged  True：没贴上任何 watch/topic 的条目直接丢掉（用于信息量大的综合源）
  rumor_prone  True：爆料类来源，按传闻规则处理
  limit     每次最多取多少条（取最新的）
  kind      "changelog"：产品更新日志，条目会带 kind 标记，inbox_view 单独列成「功能更新候选」，供「功能更新」板块挑选
  link_re   （page_links 专用）文章链接的正则
  item_re   （list_blocks 专用）列表页里一条新闻的正则，要有 title、date、url 三个命名分组
  label / link   （changelog_* 专用）条目标题前缀 / 条目指向的网页（url 是拿来抓的 Markdown 版，链接要给人看的页面）
  take      （changelog_* 专用）只看页面最前面多少条（页面很长，窗口只有 48 小时）
"""
import re

WINDOW_HOURS = 48

# ---- 谷歌新闻过滤----
# 谷歌新闻占收件箱八成以上，其中大量是股价、财经转载。采集规则排除融资、人事和股价（watchlist.md「不看的」）。
# 1) 整个发布方都是股票/投资内容的，直接丢；
# 2) 标题带股价字眼的（stock、price target、NASDAQ: 等）丢，除非发布方是正经通讯社/大媒体（它们的「stock」多半是在说公司大事）。
GN_DROP_ORIGINS = {
    "the motley fool", "marketbeat", "biggo finance", "seeking alpha", "24/7 wall st.", "orcarouter",
    "tech-insider.org", "https://tech-insider.org/", "simply wall st", "simply wall street", "zacks investment research",
    "stocktwits", "gurufocus", "tipranks", "investorplace", "barchart.com", "insider monkey", "finbold",
    "moomoo", "tradingkey", "kalkine media", "kalkine.ca", "stocks down under", "marketscreener.com",
    "indexbox", "economies.com", "fxleaders", "thestreet", "tradingview", "briefs finance", "bleap",
    # 自动生成的汇总站、模型对比站
    "emergent", "fello ai", "meteora web", "remio", "shattered.io", "fourweekmba", "kingy ai", "pasquale pillitteri",
}
GN_KEEP_ORIGINS = {
    "reuters", "bloomberg.com", "bloomberg", "cnbc", "the wall street journal", "financial times", "the verge",
    "techcrunch", "ars technica", "wired", "the information", "axios", "fortune", "the new york times", "bbc",
    "the guardian", "the washington post", "associated press", "ap news", "the economist",
}
GN_STOCK_RE = re.compile(
    r"\b(stock|stocks|share price|price target|buy rating|dividend|etfs?|should you buy|buy now|market cap)\b"
    r"|\b(nasdaq|nyse)\s?:", re.I)
# 关键词撞名的无关内容：星座（Gemini）、布加迪（Mistral）、讣告（Claude）、币价
GN_JUNK_RE = re.compile(r"horoscope|astrolog|zodiac|obituary|bugatti|exchange rate|price prediction", re.I)
USER_AGENT = ("Mozilla/5.0 (compatible; SignalInbox/1.0; "
              "+https://github.com/y8553291-netizen/signal-brief)")


def W(expr):
    """英文词边界：不用 \\b，因为 \\b 在「AI时代」这种中英相连的地方不起作用。"""
    return r"(?<![A-Za-z0-9])(?:" + expr + r")(?![A-Za-z0-9])"


# ---- 关键词规则 ----------------------------------------------------------
AI_RE = re.compile(
    W(r"AI|A\.I\.|artificial intelligence|(?i:generative)|(?i:genai)|LLMs?|(?i:chatbots?)|ChatGPT|GPT-?\d[\w.\-]*|Claude|Gemini|Copilot|(?i:machine learning)")
    + r"|人工智能|大模型|AIGC|智能体|生成式|大语言模型")

STUDY_RE = re.compile(
    r"(?i)student|study|studying|graduate route|university|universities|college|IELTS|TOEFL|English language|"
    r"post-study|education|学生|留学|学签|雅思|托福")

# 关注清单第一层：盯死的对象
WATCH_RULES = [
    ("Anthropic/Claude", re.compile(r"(?i)" + W(r"Anthropic|Claude(?: Code| Cowork)?|Mythos|Dario Amodei"))),
    ("OpenAI/ChatGPT", re.compile(r"(?i)" + W(r"OpenAI|ChatGPT|Sora|Codex|Sam Altman|GPT-?\d[\w.\-]*"))),
    ("Google/Gemini", re.compile(r"(?i)" + W(r"Gemini|DeepMind|Gemma|NotebookLM|Google AI|Veo|Nano Banana|Google Research"))),
    ("Meta/Muse", re.compile(
        r"(?-i:" + W(r"Muse(?: Spark| Wonder| Image| Video| Spark Open)?|Meta AI|Meta Superintelligence|Meta Platforms|MSL|Llama|Meta") + r")"
        r"(?!\s*-?\s*(?i:data|analysis|verse))")),
    ("英伟达", re.compile(r"(?i)" + W(r"Nvidia|GTC|Jensen Huang|Blackwell|CUDA") + r"|英伟达|黄仁勋")),
    ("苹果", re.compile(r"(?i)" + W(r"Apple|iPhone|iPad|MacBook|Mac|iOS ?\d+[\w.]*|iPadOS|macOS|visionOS|watchOS|Siri|WWDC|Apple Intelligence|Tim Cook") + r"|苹果")),
    ("SpaceX", re.compile(r"(?i)" + W(r"SpaceX|Starship|Starlink|Falcon ?(?:9|Heavy)|Starbase") + r"|星舰")),
]

# 教育、留学、语培：靠关键词组合判断（来源本身是教育类媒体的，用 watch_requires 控制）
EDU_RE = re.compile(
    r"(?i)" + W(r"education|edtech|classrooms?|teachers?|students?|universit(?:y|ies)|schools?|tutoring|curriculum|campus|ChatGPT Edu|higher ed(?:ucation)?")
    + r"|教育|高校|学生|教师|课堂|大学|学校|校长|教学|中小学|课程|教材")
STUDY_ABROAD_RE = re.compile(
    r"(?i)study abroad|international students?|student visas?|graduate route|post-study work|IELTS|TOEFL|"
    r"QS World University Rankings|visa (?:rules|policy|changes|requirements)|studying overseas|"
    r"留学|雅思|托福|学签|留学生|签证")
LANG_RE = re.compile(
    r"(?i)" + W(r"Duolingo|New Oriental|EF Education First|(?:English|language) (?:teaching|learning|training|tutoring|schools?|courses?|tests?|cent(?:er|re)s?)|"
                r"ELT|TESOL|TOEIC|ELICOS|Linguaskill") +
    r"|多邻国|新东方|英语培训|英语教学|语言培训|雅思口语|校外培训|培训机构|双减|大学英语|四、?六级|英语(?:考试|口语|学习)")

# 第二层：雷达领域
TOPIC_RULES = [
    ("人形机器人", re.compile(r"(?i)" + W(r"humanoids?|Optimus|Figure AI|Unitree|Boston Dynamics|Agility Robotics|Apptronik|1X NEO|UBTech|Agibot|AgiBot|Sanctuary AI|Neura Robotics|Figure 0\d") + r"|人形机器人|宇树")),
    ("芯片", re.compile(r"(?i)" + W(r"chips?|semiconductors?|GPUs?|TPUs?|HBM\d*|foundry|TSMC|ASML|wafers?|Cerebras|Groq|AMD|Intel|Qualcomm|Broadcom") + r"|芯片|半导体|光刻")),
    ("自动驾驶", re.compile(r"(?i)" + W(r"robotaxis?|self-driving|autonomous (?:driving|vehicles?|cars?)|Waymo|FSD|Full Self-Driving|Zoox|Pony\.ai|WeRide|Apollo Go") + r"|自动驾驶|无人驾驶|萝卜快跑")),
    ("脑机接口", re.compile(r"(?i)brain-computer interface|brain computer interface|" + W(r"BCI|Neuralink|Synchron|Paradromics|Precision Neuroscience") + r"|脑机接口")),
    ("AI全行业", re.compile(r"(?i)" + W(r"xAI|Grok|Mistral|Perplexity|Cohere|Midjourney|Stability AI|Hugging Face|Safe Superintelligence|Thinking Machines|Microsoft AI|Amazon Nova|Runway") )),
]

# 不看的：融资、人事、股价（除非直接影响重点关注产品，这一步只做提示，由定时任务判断）
MONEY_PEOPLE_RE = re.compile(
    r"(?i)" + W(r"raises?|raised|funding round|Series [A-G]|valuation|IPO|stock|shares|share price|stake|appoints?|hires?|"
                r"departs?|steps? down|poach(?:es|ed)?|layoffs?|acquires?|acquisition|buyout") +
    r"|融资|估值|股价|上市|任命|离职|跳槽|裁员|收购")
# 教育、留学、语培三项里「raises」多半是「提高门槛/费用」，不算融资；
# 这三项只认明确的融资股价词。
MONEY_STRONG_RE = re.compile(
    r"(?i)" + W(r"funding round|Series [A-G]|valuation|IPO|stock|shares|share price|stake|layoffs?|acquires?|acquisition|buyout") +
    r"|融资|估值|股价|裁员|收购")

LAYER1 = {"Anthropic/Claude", "OpenAI/ChatGPT", "Google/Gemini", "Meta/Muse", "英伟达", "苹果", "SpaceX",
          "AI与教育", "留学与签证政策", "英语教学与语言培训行业"}
EDU_EXEMPT = {"AI与教育", "留学与签证政策", "英语教学与语言培训行业"}   # 中国区消息也照常收的三项
RADAR = {"人形机器人", "芯片", "自动驾驶", "脑机接口", "AI全行业"}

# ---- 信源清单 ------------------------------------------------------------
def _gn(sid, name, q, watch=(), layer=2, region="intl", limit=100, requires=None, keep=False, topic=None):
    d = dict(id=sid, name=name, type="gnews", q=q, tier=5, role="lead", region=region,
             watch=list(watch), layer=layer, limit=limit, watch_requires=requires, keep_only_tagged=keep)
    if topic:
        d["topic"] = topic        # 谷歌新闻「头条」栏目（TECHNOLOGY / SCIENCE），不是关键词搜索
    return d


SOURCES = [
    # ===== 第一层 · 官方一手 =====
    dict(id="openai", name="OpenAI 官网", type="rss", url="https://openai.com/news/rss.xml",
         tier=1, role="primary", region="intl", watch=["OpenAI/ChatGPT"], limit=40),
    # ChatGPT 桌面端 / Codex 的页面原先在 developers.openai.com/codex/changelog，
    # 现在跳转到 learn.chatgpt.com；GitHub 发版镜像（Codex CLI 0.xxx 这类）不收，只收官方写的条目。
    dict(id="openai-chatgpt-codex-changelog", name="ChatGPT 与 Codex 更新日志（OpenAI）", type="changelog_codex",
         url="https://learn.chatgpt.com/docs/changelog", link="https://learn.chatgpt.com/docs/changelog", take=40,
         tier=1, role="primary", region="intl", watch=["OpenAI/ChatGPT"], kind="changelog", limit=30),
    # ChatGPT 发布说明：WebFetch 打不开这个域名，脚本直接抓可以
    dict(id="chatgpt-release-notes", name="ChatGPT 发布说明", type="changelog_chatgpt",
         url="https://help.openai.com/en/articles/6825453-chatgpt-release-notes",
         tier=1, role="primary", region="intl", watch=["OpenAI/ChatGPT"], kind="changelog", limit=20),
    # 重大模型发布不在 /news/ 下，而是单独的页面（如 /claude-opus-5-6-and-sonnet-5-6）
    dict(id="anthropic-news", name="Anthropic 新闻页", type="page_links", url="https://www.anthropic.com/news",
         link_re=r"^https://www\.anthropic\.com/(?:claude-[a-z0-9\-]+|news/(?!(?:announcements|features|partnerships|policy|product|safeguards|security)$)[a-z0-9\-]+)$",  # 跳过分类页
         tier=1, role="primary", region="intl", watch=["Anthropic/Claude"]),
    dict(id="claude-notes", name="Claude 发布说明", type="release_notes",
         url="https://claude.com/changelog",   # 原 support.claude.com 发布说明页已 302 跳到这里
         tier=1, role="primary", region="intl", watch=["Anthropic/Claude"], kind="changelog"),
    # Claude Code 更新日志（逐版本，官方文档站，内容来自 GitHub CHANGELOG.md）。
    # 每周摘要页（whats-new）9 月中旬后停更，已停用。
    # 抓的是页面的 Markdown 版（网址后加 .md），比 HTML 好解析；条目链接指向给人看的页面。
    dict(id="claude-code-changelog", name="Claude Code 更新日志", type="changelog_update",
         url="https://code.claude.com/docs/en/changelog.md", link="https://code.claude.com/docs/en/changelog",
         label="Claude Code", take=15, tier=1, role="primary", region="intl", watch=["Anthropic/Claude"],
         kind="changelog", limit=15),
    dict(id="gemini-release-notes", name="Gemini 发布说明", type="changelog_gemini", url="https://gemini.google/release-notes/",
         tier=1, role="primary", region="intl", watch=["Google/Gemini"], kind="changelog", limit=20),
    dict(id="gemini-notebook", name="Gemini Notebook 官方博客", type="rss",   # 原 NotebookLM
         url="https://blog.google/innovation-and-ai/products/gemini-notebook/rss/",
         tier=1, role="primary", region="intl", watch=["Google/Gemini"], kind="changelog", limit=10),
    dict(id="gemini-app-blog", name="Gemini 官方博客", type="rss", url="https://blog.google/products-and-platforms/products/gemini/rss/",
         tier=1, role="primary", region="intl", watch=["Google/Gemini"], limit=20),
    # 谷歌课堂、文档、Meet 等的更新，多数和 AI、教育无关，只留打上标签的
    dict(id="workspace-updates", name="Google Workspace 更新", type="rss",
         url="https://workspaceupdates.googleblog.com/feeds/posts/default?alt=rss",
         tier=1, role="primary", region="intl", keep_only_tagged=True, limit=25),
    dict(id="deepmind", name="Google DeepMind 博客", type="rss", url="https://deepmind.google/blog/rss.xml",
         tier=1, role="primary", region="intl", watch=["Google/Gemini"], limit=30),
    dict(id="google-ai", name="Google AI 栏目", type="rss",
         url="https://blog.google/innovation-and-ai/technology/ai/rss/",
         tier=1, role="primary", region="intl", watch=["Google/Gemini"], limit=30),
    dict(id="google-research", name="Google Research 博客", type="rss", url="https://research.google/blog/rss/",
         tier=1, role="primary", region="intl", watch=["Google/Gemini"], limit=20),
    dict(id="meta-ai", name="Meta AI 博客", type="page_links", url="https://ai.meta.com/blog/",
         link_re=r"^https://ai\.meta\.com/blog/[a-z0-9\-]+/?$",
         tier=1, role="primary", region="intl", watch=["Meta/Muse"]),
    # Meta AI 博客 2026 年 7 月后基本停更，Meta 的 AI 发布改在新闻中心发；新闻中心题材很杂，只留 AI 相关的
    dict(id="meta-newsroom", name="Meta 新闻中心", type="rss", url="https://about.fb.com/news/feed/",
         tier=1, role="primary", region="intl", watch=["Meta/Muse"], watch_requires="ai", keep_only_tagged=True, limit=30),
    dict(id="nvidia-blog", name="英伟达博客", type="rss", url="https://blogs.nvidia.com/feed/",
         tier=1, role="primary", region="intl", watch=["英伟达"], limit=30),
    dict(id="nvidia-news", name="英伟达新闻中心", type="rss", url="https://nvidianews.nvidia.com/releases.xml",
         tier=1, role="primary", region="intl", watch=["英伟达"], limit=30),
    # x.ai/news 会跳转到 spacexsi.com/news，两个域名都认
    dict(id="xai-news", name="xAI 新闻页", type="page_links", url="https://x.ai/news",
         link_re=r"^https://(?:x\.ai|spacexsi\.com)/news/[a-z0-9.\-]+/?$",
         tier=1, role="primary", region="intl", watch=[], layer=2),
    dict(id="apple-newsroom", name="Apple Newsroom", type="rss", url="https://www.apple.com/newsroom/rss-feed.rss",
         tier=1, role="primary", region="intl", watch=["苹果"], limit=30),
    dict(id="apple-dev-releases", name="Apple 开发者版本发布", type="rss",
         url="https://developer.apple.com/news/releases/rss/releases.rss",
         tier=1, role="primary", region="intl", watch=["苹果"], limit=30),
    dict(id="apple-dev-news", name="Apple 开发者新闻", type="rss", url="https://developer.apple.com/news/rss/news.rss",
         tier=1, role="primary", region="intl", watch=["苹果"], limit=30),
    dict(id="macrumors", name="MacRumors", type="rss", url="https://feeds.macrumors.com/MacRumors-All",
         tier=3, role="primary", region="intl", watch=["苹果"], rumor_prone=True, limit=30),
    dict(id="9to5mac", name="9to5Mac", type="rss", url="https://9to5mac.com/feed/",
         tier=3, role="primary", region="intl", watch=["苹果"], rumor_prone=True, limit=30),
    dict(id="spacex-updates", name="SpaceX 官网更新", type="spacex_updates",
         url="https://content.spacex.com/api/spacex-website/updates",
         tier=1, role="primary", region="intl", watch=["SpaceX"]),
    dict(id="spacex-launches", name="SpaceX 发射日程（Launch Library）", type="launch_library",
         url="https://ll.thespacedevs.com/2.3.0/launches/", tier=3, role="primary", region="intl",
         watch=["SpaceX"], layer=3),
    dict(id="hf-blog", name="Hugging Face 博客", type="rss", url="https://huggingface.co/blog/feed.xml",
         tier=1, role="primary", region="intl", watch=[], layer=2, limit=20),
    dict(id="mistral", name="Mistral 新闻", type="rss", url="https://mistral.ai/news/rss",
         tier=1, role="primary", region="intl", watch=[], layer=2, limit=20),

    # ===== 教育 / 留学 / 语培（全球与中国区都看）=====
    dict(id="edsurge", name="EdSurge", type="rss", url="https://www.edsurge.com/articles_rss",
         tier=4, role="primary", region="intl", watch=["AI与教育"], watch_requires="ai", keep_only_tagged=True, limit=40),
    dict(id="insidehighered", name="Inside Higher Ed", type="rss", url="https://www.insidehighered.com/rss.xml",
         tier=4, role="primary", region="intl", watch=["AI与教育"], watch_requires="ai", keep_only_tagged=True, limit=40),
    dict(id="ukvi", name="英国签证与移民局（GOV.UK）", type="rss",
         url="https://www.gov.uk/government/organisations/uk-visas-and-immigration.atom",
         tier=1, role="primary", region="intl", watch=["留学与签证政策"], watch_requires="study", keep_only_tagged=True, limit=40),
    dict(id="icef", name="ICEF Monitor", type="rss", url="https://monitor.icef.com/feed/",
         tier=4, role="primary", region="intl", watch=["留学与签证政策"], limit=30),
    dict(id="pie-news", name="The PIE News", type="rss", url="https://thepienews.com/feed/",
         tier=4, role="primary", region="intl", watch=["留学与签证政策"], limit=30),
    dict(id="ielts", name="雅思官方（IELTS）", type="page_links", url="https://ielts.org/news-and-insights",
         link_re=r"^https://ielts\.org/news-and-insights/[a-z0-9\-]+$",
         tier=1, role="primary", region="intl", watch=["留学与签证政策"]),
    dict(id="moe", name="教育部（工作动态）", type="page_links", url="http://www.moe.gov.cn/jyb_xwfb/gzdt_gzdt/",
         link_re=r"^https?://www\.moe\.gov\.cn/.*/t\d{8}_\d+\.html$",
         tier=1, role="primary", region="cn", watch=["AI与教育"], watch_requires="ai", keep_only_tagged=True),
    # 政策出台当天的官方解读，不进上面的「工作动态」（如 2026-11-30《中小学生人工智能素养框架》答记者问）
    dict(id="moe-qa", name="教育部（政策答记者问）", type="page_links", url="http://www.moe.gov.cn/jyb_xwfb/s271/",
         link_re=r"^https?://www\.moe\.gov\.cn/jyb_xwfb/s271/.*/t\d{8}_\d+\.html$",
         tier=1, role="primary", region="cn", watch=["AI与教育"], watch_requires="ai", keep_only_tagged=True),
    dict(id="jyb", name="中国教育报", type="page_links", url="http://www.jyb.cn/",
         link_re=r"^https?://www\.jyb\.cn/.*/t\d{8}_\d+\.html$", watch=["AI与教育"], watch_requires="ai",
         keep_only_tagged=True, tier=4, role="primary", region="cn"),

    # 出国机会。2026-12 逐个试过、没有收的：澳洲内政部（403，日期改看驻华使馆网页）、新西兰移民局订阅源（404）、德国 Make it in Germany（没有订阅源）
    dict(id="ircc", name="加拿大移民部（IRCC）", type="rss",
         url="https://api.io.canada.ca/io-server/gc/news/en/v2?dept=departmentofcitizenshipandimmigration&sort=publishedDate&orderBy=desc&pick=20&format=atom",
         tier=1, role="primary", region="intl", watch=["留学与签证政策"], limit=20),

    # AI 教学工具和教学方法：老师亲手试过的介绍，不带 AI 的好方法也要，所以不按 AI 关键词过滤。
    # 只当线索，写之前回到工具官网或原始研究核实。停更没收：Future Teach、AI x Education、Scott Thornbury；打不开：TeachingEnglish、剑桥 ELT 博客
    dict(id="jisc-ai", name="Jisc 国家 AI 中心（英国高校）", type="rss", url="https://nationalcentreforai.jiscinvolve.org/wp/feed/",
         tier=4, role="primary", region="intl", watch=["AI与教育"], limit=10),
    dict(id="ferlazzo", name="Larry Ferlazzo（英语教师博客）", type="rss", url="https://larryferlazzo.edublogs.org/feed/",
         tier=5, role="lead", region="intl", watch=["AI与教育"], limit=20),
    dict(id="peachey", name="Nik Peachey（英语教学工具）", type="rss", url="https://nikpeachey.substack.com/feed",
         tier=5, role="lead", region="intl", watch=["AI与教育"], limit=10),
    dict(id="control-alt-achieve", name="Control Alt Achieve（谷歌工具教学用法）", type="rss",
         url="https://www.controlaltachieve.com/feeds/posts/default?alt=rss",
         tier=5, role="lead", region="intl", watch=["AI与教育"], limit=10),
    dict(id="ditch-that-textbook", name="Ditch That Textbook（课堂工具和做法）", type="rss", url="https://ditchthattextbook.com/feed/",
         tier=5, role="lead", region="intl", watch=["AI与教育"], limit=10),
    dict(id="sandy-millin", name="Sandy Millin（英语教学做法）", type="rss", url="https://sandymillin.wordpress.com/feed/",
         tier=5, role="lead", region="intl", watch=["英语教学与语言培训行业"], limit=10),
    dict(id="conti", name="Gianfranco Conti（语言教学法）", type="rss", url="https://gianfrancoconti.com/feed/",
         tier=5, role="lead", region="intl", watch=["英语教学与语言培训行业"], limit=10),
    dict(id="learning-scientists", name="The Learning Scientists（学习方法研究）", type="rss", url="https://www.learningscientists.org/blog?format=rss",
         tier=5, role="lead", region="intl", watch=["英语教学与语言培训行业"], limit=10),
    dict(id="producthunt-languages", name="Product Hunt：语言学习新产品", type="rss", url="https://www.producthunt.com/feed?category=languages",
         tier=5, role="lead", region="intl", watch=["英语教学与语言培训行业"], limit=10),

    # 英语教学与语言培训行业。2026-12 逐个试过、没有收的：
    # 新东方、好未来、有道、多邻国的投资者关系页（403，美通社镜像上基本只有财报）；新东方企业网首页（能抓，但多是考研、信息学活动稿）；
    # British Council 各站和雅思中国报名站（403）；ETS 新闻中心（列表靠脚本加载，拿不到日期）；培生 PTE、英孚新闻页（一年只有几条）。
    # 多邻国博客总订阅源大多是词汇文章，只订「公告」栏目
    dict(id="duolingo", name="多邻国公告（Duolingo）", type="rss", url="https://blog.duolingo.com/hub/announcements/rss/",
         tier=1, role="primary", region="intl", watch=["英语教学与语言培训行业"], limit=15),
    dict(id="speak", name="Speak 官方博客（AI 口语）", type="page_links", url="https://www.speak.com/blog",
         link_re=r"^https://www\.speak\.com/blog/[a-z0-9\-]+/?$",
         tier=1, role="primary", region="intl", watch=["英语教学与语言培训行业"]),
    dict(id="cambridge-english", name="剑桥英语考评部（Cambridge English）", type="page_links",
         url="https://www.cambridgeenglish.org/news/",
         link_re=r"^https://www\.cambridgeenglish\.org/news/view/[a-z0-9\-]+/?$",
         tier=1, role="primary", region="intl", watch=["英语教学与语言培训行业"]),
    dict(id="english-uk", name="英国英语培训行业协会（English UK）", type="list_blocks",
         url="https://www.englishuk.com/en/about-us/news-press/english-uk-news",
         item_re=r'<div class="title">(?P<title>(?:(?!<div).)*?)</div>\s*<div class="date">(?P<date>[^<]*)</div>.*?<a href="(?P<url>[^"]*newsId=\d+)"',
         tier=1, role="primary", region="intl", watch=["英语教学与语言培训行业"]),
    dict(id="english-australia", name="澳大利亚英语培训行业协会（English Australia）", type="rss",
         url="https://www.englishaustralia.com.au/associationnews/rss",
         tier=1, role="primary", region="intl", watch=["英语教学与语言培训行业"], limit=10),
    dict(id="el-gazette", name="EL Gazette（英语教学行业媒体）", type="rss", url="https://www.elgazette.com/feed/",
         tier=4, role="primary", region="intl", watch=["英语教学与语言培训行业"], limit=10),

    # ===== 第三层 · 主流媒体 =====
    dict(id="techcrunch-ai", name="TechCrunch AI", type="rss",
         url="https://techcrunch.com/category/artificial-intelligence/feed/",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=30),
    dict(id="verge-ai", name="The Verge AI", type="rss", url="https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=30),
    dict(id="ars-ai", name="Ars Technica AI", type="rss", url="https://arstechnica.com/ai/feed/",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=30),
    dict(id="wired-ai", name="Wired AI", type="rss", url="https://www.wired.com/feed/tag/ai/latest/rss",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=30),
    dict(id="mit-tr-ai", name="MIT Technology Review AI", type="rss",
         url="https://www.technologyreview.com/topic/artificial-intelligence/feed",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=20),
    dict(id="the-decoder", name="The Decoder", type="rss", url="https://the-decoder.com/feed/",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=30),
    dict(id="qbitai", name="量子位", type="rss", url="https://www.qbitai.com/feed",
         tier=3, role="primary", region="cn", watch=[], layer=2, limit=30),

    # ===== 雷达领域专业源=====
    # 这些源题材比雷达领域宽，所以用 keep_only_tagged：标题没命中 TOPIC_RULES 的丢掉；
    # 题材完全对口的（Waymo 官方博客、IEEE 半导体）用 default_topics 直接贴标签。
    dict(id="ieee-robotics", name="IEEE Spectrum 机器人", type="rss", url="https://spectrum.ieee.org/feeds/topic/robotics.rss",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=30, keep_only_tagged=True),
    dict(id="tc-robotics", name="TechCrunch 机器人", type="rss", url="https://techcrunch.com/category/robotics/feed/",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=20, keep_only_tagged=True),
    dict(id="waymo", name="Waymo 官方博客", type="rss", url="https://waymo.com/blog/rss.xml",
         tier=1, role="primary", region="intl", watch=[], layer=2, limit=15, default_topics=["自动驾驶"]),
    dict(id="electrek", name="Electrek", type="rss", url="https://electrek.co/feed/",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=50, keep_only_tagged=True),
    dict(id="tc-transport", name="TechCrunch 交通", type="rss", url="https://techcrunch.com/category/transportation/feed/",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=20, keep_only_tagged=True),
    dict(id="verge-transport", name="The Verge 交通", type="rss", url="https://www.theverge.com/rss/transportation/index.xml",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=10, keep_only_tagged=True),
    dict(id="ieee-semis", name="IEEE Spectrum 半导体", type="rss", url="https://spectrum.ieee.org/feeds/topic/semiconductors.rss",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=30, default_topics=["芯片"]),
    dict(id="ieee-biomed", name="IEEE Spectrum 生物医学", type="rss", url="https://spectrum.ieee.org/feeds/topic/biomedical.rss",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=30, keep_only_tagged=True),
    dict(id="stat-neuro", name="STAT 神经科学", type="rss", url="https://www.statnews.com/topic/neuroscience/feed/",
         tier=3, role="primary", region="intl", watch=[], layer=2, limit=20, keep_only_tagged=True),

    # ===== 第五层 · 查漏（只当线索）=====
    dict(id="techmeme", name="Techmeme", type="rss", url="https://www.techmeme.com/feed.xml",
         tier=5, role="lead", region="intl", watch=[], layer=0, limit=50),
    dict(id="hn", name="Hacker News 首页（≥100 分）", type="hn",
         url="https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=40",
         tier=5, role="lead", region="intl", watch=[], layer=0, min_points=100),
    dict(id="hf-papers", name="Hugging Face 每日论文（前 12）", type="hf_papers",
         url="https://huggingface.co/api/daily_papers", tier=5, role="lead", region="intl",
         watch=[], layer=0, limit=12),
    dict(id="ai-news-radar", name="AI News Radar（中转站）", type="ai_news_radar",
         url="https://raw.githubusercontent.com/LearnPrompt/ai-news-radar/master/data/latest-24h.json",
         tier=5, role="lead", region="intl", watch=[], layer=0, limit=200),
    dict(id="follow-builders", name="Follow Builders（AI 圈人物 X）", type="follow_builders",
         url="https://raw.githubusercontent.com/zarazhangrui/follow-builders/main/feed-x.json",
         tier=5, role="lead", region="intl", watch=[], layer=0, limit=60),

    # ===== Google 新闻关键词搜索（共识判断 + 清单外线索；链接是跳转地址，只当线索）=====
    # 每组最多返回 100 条，全部保留：条数上限是按时间留最新的，热门组会只剩最近两三个小时，把前一天白天的大新闻挤掉。
    # 圈外位的来源：谷歌新闻科技、科学两个头条栏目。关键词搜索都是清单内的，清单外的大事只能靠这种「编辑挑的头条」发现；
    # 编辑挑选的热门条目，只当线索，不当出处。layer=0：没命中清单就是清单外。
    _gn("gn-top-tech", "Google 新闻头条：科技", "", layer=0, topic="TECHNOLOGY"),
    _gn("gn-top-science", "Google 新闻头条：科学", "", layer=0, topic="SCIENCE"),
    # 关键词搜索：几个对象合成一组，条目归到哪个对象由标题关键词（WATCH_RULES / TOPIC_RULES）决定
    _gn("gn-ai-labs", "Google 新闻：Anthropic / OpenAI", "Anthropic OR Claude OR OpenAI OR ChatGPT when:2d"),
    _gn("gn-google-meta", "Google 新闻：Gemini / Meta AI",
        'Gemini OR DeepMind OR "Meta AI" OR "Muse Spark" OR "Meta Superintelligence" when:2d'),
    _gn("gn-nvidia-apple-spacex", "Google 新闻：英伟达 / 苹果 / SpaceX",
        'Nvidia OR SpaceX OR Starship OR iPhone OR macOS OR "Apple Intelligence" when:2d'),
    _gn("gn-ai-industry", "Google 新闻：xAI / Mistral 等海外 AI 公司", "xAI OR Grok OR Mistral OR Perplexity when:2d"),
    # 美欧的 AI 法规、白宫文件和诉讼：标题里常常没有公司名，上面几组搜不到
    _gn("gn-ai-policy", "Google 新闻：AI 政策与诉讼", '"AI" ("White House" OR Congress OR regulation OR "AI Act" OR lawsuit) when:2d'),
    _gn("gn-frontier", "Google 新闻：机器人 / 芯片 / 自动驾驶 / 脑机接口",
        '"humanoid robot" OR "AI chip" OR TSMC OR robotaxi OR Waymo OR Neuralink OR "brain-computer interface" when:2d'),
    _gn("gn-edu-ai", "Google 新闻：AI 与教育", '"AI" education OR "ChatGPT Edu" OR "Claude for Education" OR "Gemini for Education" when:2d',
        ["AI与教育"], layer=1, requires="ai", keep=True),
    _gn("gn-abroad", "Google 新闻：留学、签证、雅思", '"international students" visa OR "study abroad" OR "graduate route" OR IELTS OR "QS World University Rankings" when:2d',
        ["留学与签证政策"], layer=1),
    _gn("gn-opportunity", "Google 新闻：打工度假、毕业后工作、人才签证、奖学金",
        '"working holiday" visa OR "post-study work" OR "youth mobility" OR "talent visa" OR "job seeker visa" OR "scholarship applications open" when:2d',
        ["留学与签证政策"], layer=1),
    _gn("gn-edu-tools", "Google 新闻：AI 学习和教学工具",
        '"AI tutor" OR "study mode" OR "NotebookLM" OR "Gemini Notebook" OR "AI speaking practice" OR "for teachers" AI tool when:2d',
        ["AI与教育"], layer=1, requires="ai", keep=True),
    _gn("gn-english", "Google 新闻：语言学习与英语培训", 'Duolingo OR "language learning" OR "English language teaching" when:2d',
        ["英语教学与语言培训行业"], layer=1),
    _gn("gn-zh-edu", "Google 新闻（中文）：教育部与 AI 教育", "教育部 人工智能 教育 when:2d", ["AI与教育"], layer=1, region="cn", requires="ai", keep=True),
    _gn("gn-zh-abroad-english", "Google 新闻（中文）：留学与英语培训", "留学 签证 OR 雅思 OR 新东方 OR 英语培训 OR 多邻国 when:2d",
        region="cn", keep=True),
    _gn("gn-zh-opportunity", "Google 新闻（中文）：打工度假、工签、奖学金", "打工度假 OR 毕业生工签 OR 人才签证 OR 留学奖学金 申请 when:2d",
        ["留学与签证政策"], layer=1, region="cn"),
]

GNEWS_LOCALES = {
    "intl": dict(hl="en-US", gl="US", ceid="US:en"),
    "cn": dict(hl="zh-CN", gl="CN", ceid="CN:zh-Hans"),
}

# AI News Radar：只取这些来源类型；AIHOT 来源的条目不收（对方条款不允许公开镜像）
RADAR_KEEP_TIERS = {"official": 1, "ai_media": 3, "advanced": 3, "ai_vertical": 3}
RADAR_DROP_SITES = {"AI HOT"}
