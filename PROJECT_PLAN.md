## 1. 项目目标

> 在树莓派上，复用现有项目 **`epaper-with-raspberrypi`** 的电子墨水屏驱动和显示能力，新建仓库 **`epaper-with-ai-news`**。
> 定期抓取「AI 相关资讯」的 RSS/新闻源，挑选最新几条，排版成一张图片，推送到电子墨水屏显示。

**功能要求：**

1. 支持配置多个 AI 新闻 RSS 源，默认提供几条可用示例。
2. 每次刷新时：

   * 从所有 RSS 源拉取最新文章
   * 去重、按时间排序
   * 选出前 N 条，生成「标题列表」+ 日期时间 + 数据来源
   * 排版到一张适合电子墨水屏的黑白图片上
   * 调用现有 e-paper 驱动库显示
3. 通过 `cron` 或 `systemd timer` 每隔一段时间（比如每 30 分钟 / 每小时）自动更新。
4. 所有参数（屏幕分辨率、字体、RSS 列表、刷新间隔等）可在配置文件中修改，无需改代码。
5. 网络异常、RSS 获取失败时，显示友好的错误提示（例如「网络异常，暂时无法获取 AI 新闻」）。

---

## 2. AI 新闻数据源设计

建议使用通用的 RSS 作为数据源，树莓派端只做 HTTP + RSS 解析，不接 AI API，避免增加 Key 管理和费用复杂度。

### 2.1 配置文件中的默认 RSS 源（示例）

可以在 `config.yml` 里预置几条（用户可增删）：

* **Wired – Artificial Intelligence RSS**
  URL：`https://www.wired.com/feed/tag/ai/latest/rss` ([WIRED][1])
  说明：科技媒体 WIRED 的 AI 专题新闻，更新频率高。

* **AI Weekly RSS**
  URL：`https://aiweekly.co/rss` ([BytePlus][2])
  说明：每周整理 AI 相关文章、工具与研究，偏精选合集。

* **Artificial Intelligence Blog – AI News**
  URL（示例）：可以从该站点提供的 AI News RSS 选择，例如 `https://www.artificial-intelligence.blog/category/news/feed`（让 Claude 实际再确认） ([Artificial Intelligence Blog][3])

* **MIT / NVIDIA / Reddit 等可选源**
  可以参考 GitHub 上的 AI / ML RSS feed 整理仓库，选一两个补充：([GitHub][4])

  * MIT AI news
  * NVIDIA AI Blog
  * Reddit r/artificial（注意内容质量 & 语言）

> **给 Claude 的要求**：
>
> 1. 把 RSS 源做成配置化（`config.yml`），不要写死在代码里；
> 2. 单个源挂掉时，不要影响其它源，日志里记录错误即可；
> 3. 解析 RSS 时，优先使用字段：标题、发布时间（pubDate）、链接、来源名称。

---

## 3. 仓库结构规划（epaper-with-ai-news）

建议 Claude 生成类似结构（与现有仓库风格尽量统一）：

```text
epaper-with-ai-news/
  ├─ src/
  │   ├─ config.py              # 读取/解析 config.yml
  │   ├─ rss_sources.py         # AI 新闻数据源相关逻辑（拉取+解析）
  │   ├─ news_model.py          # 定义 Article 数据结构
  │   ├─ layout.py              # 文本排版与行宽计算
  │   ├─ render.py              # 使用 PIL 把新闻渲染成图片
  │   ├─ epaper_driver.py       # 封装对旧项目里 e-paper 驱动的调用
  │   └─ main.py                # 主入口：抓取 → 渲染 → 显示
  │
  ├─ config.yml                 # 全局配置（屏幕、字体、RSS、刷新策略）
  ├─ scripts/
  │   ├─ install.sh             # 安装依赖、创建虚拟环境、安装 systemd/cron
  │   ├─ run-once.sh            # 手动执行一次更新
  │   ├─ ai-news-epaper.service # systemd service
  │   └─ ai-news-epaper.timer   # systemd timer（刷新周期）
  │
  ├─ docs/
  │   ├─ ARCHITECTURE.md        # 项目架构说明
  │   └─ CLAUDE_TASKS.md        # 对 Claude Code 的说明和使用方式
  │
  ├─ README.md
  └─ requirements.txt
```

> **给 Claude 的要求**：
>
> * 请参考 `goodniuniu/epaper-with-raspberrypi` 仓库的结构和代码风格，尽量复用原有的电子墨水屏驱动代码（如 `epd_*.py` 之类），不要重复造轮子。
> * `epaper_driver.py` 只做简洁封装：接收一张 PIL Image，然后调用旧项目里已经验证过的显示函数。

---

## 4. 配置文件 `config.yml` 设计

示例配置，便于 Claude 直接照着生成：

```yaml
display:
  width: 800          # 电子墨水屏宽度（像素），可根据实际型号修改
  height: 480         # 高度
  rotation: 0         # 旋转角度（0 / 90 / 180 / 270）
  font_file: "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
  font_size_title: 28
  font_size_headline: 22
  font_size_meta: 16
  line_spacing: 4     # 行间距像素
  margin: 12          # 四周边距

feeds:
  - name: "Wired AI"
    url: "https://www.wired.com/feed/tag/ai/latest/rss"
    enabled: true
  - name: "AI Weekly"
    url: "https://aiweekly.co/rss"
    enabled: true
  - name: "AI Blog News"
    url: "https://www.artificial-intelligence.blog/category/news/feed"
    enabled: false

refresh:
  max_articles: 8        # 每次显示的最大新闻条数
  lookback_hours: 24     # 只取最近 24 小时内的文章（避免太旧）
  interval_minutes: 60   # systemd timer / cron 刷新间隔
  timezone: "Asia/Shanghai"

logging:
  level: "INFO"
  logfile: "/var/log/ai-news-epaper.log"

network:
  timeout_seconds: 10
  retries: 2
```

---

## 5. 主要模块职责说明（方便 Claude 拆文件）

### 5.1 `news_model.py`

* 定义一个简单的数据类，例如：

```python
@dataclass
class Article:
    title: str
    published_at: datetime
    source: str
    link: str
```

* 用于在模块间传递统一的数据结构。

### 5.2 `rss_sources.py`

**职责：**

1. 从 `config` 中读取所有启用的 RSS 源。
2. 对每条 RSS：

   * 使用 `feedparser` 或标准库 `xml` 解析 RSS。
   * 把每条 item 转为 `Article` 对象。
3. 合并所有源的 Article：

   * 按 `link` 去重。
   * 按 `published_at` 降序排序。
   * 过滤掉发布时间超出 `lookback_hours` 的文章。
   * 返回前 `max_articles` 条。

> **给 Claude 的要求**：
>
> * 请使用一个简单、稳定的 RSS 解析库，比如 `feedparser`（在 `requirements.txt` 中加入）。
> * 网络错误要捕获（requests.exceptions），写入日志，继续处理其它源。
> * 时间解析要考虑 RSS 中不同格式的日期（可以使用 `dateutil.parser.parse`）。

### 5.3 `layout.py`

**职责：**

* 把 Article 列表转成「若干行文本」，每行不超过屏幕允许的宽度。
* 主要逻辑：

  * 计算一行能容纳多少像素宽（`display.width - 2 * margin`）。
  * 使用 PIL 的 `ImageDraw.textlength` 结合字体，逐字切分标题。
  * 标题过长自动换行；每条新闻前可以加一个 `•` 或序号。
  * 每条新闻最多显示若干行，避免占满屏幕。

**示例布局：**

* 顶部：`AI NEWS  + 当前日期时间`
* 中部：新闻列表
* 底部：`Last update: 2025-11-19 09:00` 或 `n sources`

### 5.4 `render.py`

**职责：**

* 创建一个大小为 `display.width x display.height` 的单色 PIL Image。
* 绘制：

  * 白底（或者反色，视硬件而定）。
  * 标题栏（例如粗体「AI NEWS」）。
  * 每条新闻的标题文本。
  * 底部状态栏（更新时间、新闻数量）。
* 返回 PIL Image 对象。

> **给 Claude 的要求**：
>
> * 仅用黑白，不要灰度，便于电子墨水屏显示清晰。
> * 注意行间距和边距，避免文字贴边。
> * 通过函数参数传入字体和配置，而不是写死 Magic Number。

### 5.5 `epaper_driver.py`

**职责：**

* 封装对原仓库 `epaper-with-raspberrypi` 中 e-paper 驱动的调用。
* 例如（伪代码）：

```python
from waveshare_epd import epd7in5_V2  # 视旧项目而定

def init_display():
    epd = epd7in5_V2.EPD()
    epd.init()
    epd.Clear()
    return epd

def display_image(epd, image):
    # image 为 PIL.Image 对象
    epd.display(epd.getbuffer(image))
    epd.sleep()
```

> **给 Claude 的要求**：
>
> * 请假定旧项目中已经存在合适的驱动模块；新项目仅需导入并调用。
> * 提供一个小 demo 脚本 `scripts/run-once.sh`，方便调试屏幕显示。

### 5.6 `main.py`

**职责：** 串联 整个流程：

```python
def main():
    # 1. 加载配置
    # 2. 初始化日志
    # 3. 从 RSS 获取 Article 列表
    # 4. 如果为空，构造一个「暂时没有最新 AI 新闻」的占位内容
    # 5. 排版 -> 行列表
    # 6. 渲染成 PIL Image
    # 7. 调用 epaper_driver 显示
```

---

## 6. 定时任务（systemd 或 cron）

### 6.1 systemd service 示例

`ai-news-epaper.service`：

```ini
[Unit]
Description=AI News E-paper Updater
After=network-online.target

[Service]
Type=oneshot
WorkingDirectory=/home/pi/epaper-with-ai-news
ExecStart=/usr/bin/python3 -m src.main
User=pi

[Install]
WantedBy=multi-user.target
```

### 6.2 systemd timer 示例

`ai-news-epaper.timer`：

```ini
[Unit]
Description=Run AI News E-paper updater periodically

[Timer]
OnBootSec=5min
OnUnitActiveSec=60min   # 与 config.yml 中 interval_minutes 保持一致
Unit=ai-news-epaper.service

[Install]
WantedBy=timers.target
```

> **给 Claude 的要求**：
>
> * 在 `scripts/install.sh` 中自动创建软链接并执行：
>
>   * `sudo cp scripts/ai-news-epaper.service /etc/systemd/system/`
>   * `sudo cp scripts/ai-news-epaper.timer /etc/systemd/system/`
>   * `sudo systemctl daemon-reload && sudo systemctl enable --now ai-news-epaper.timer`

---

## 7. 可以直接给 Claude Code 的完整 Prompt 模板

你可以复制下面这段，作为对 Claude Code 的“总指挥说明”：

> 你现在是一个为树莓派项目写代码的 AI 开发助手。
> 我已经有一个成功运行的项目：`git@github.com:goodniuniu/epaper-with-raspberrypi.git`，里面包含了电子墨水屏（e-paper）的驱动和基础展示能力。
> 现在我要新建仓库：`epaper-with-ai-news`，目标是在树莓派上定期抓取 AI 相关新闻（通过 RSS），并将最新几条新闻排版后显示到电子墨水屏上。
>
> 请按照下面的详细需求，**直接生成完整项目代码和文件结构**：
>
> * 仓库结构：`src/`、`scripts/`、`docs/`、`config.yml`、`requirements.txt`，结构和职责说明见以下要求。
> * 请使用 Python3，遵循模块划分：`config.py`、`rss_sources.py`、`news_model.py`、`layout.py`、`render.py`、`epaper_driver.py`、`main.py`。
> * RSS 源不要写死在代码里，而是写在 `config.yml` 的 `feeds` 下，示例包含：
>
>   * Wired AI: [https://www.wired.com/feed/tag/ai/latest/rss](https://www.wired.com/feed/tag/ai/latest/rss)
>   * AI Weekly: [https://aiweekly.co/rss](https://aiweekly.co/rss)
>   * Artificial Intelligence Blog News: [https://www.artificial-intelligence.blog/category/news/feed](https://www.artificial-intelligence.blog/category/news/feed)
> * 解析 RSS 时，合并所有源，按发布时间排序，去重，取前 N 条（由配置控制）。
> * 排版时，要考虑屏幕分辨率、字体大小、边距和行间距，避免文字溢出。
> * 渲染时使用 PIL 生成黑白图片，保留顶部标题「AI NEWS」、日期时间、新闻列表和底部更新时间。
> * 电子墨水屏驱动请尽量复用 `epaper-with-raspberrypi` 仓库里的模块，只做一层 `epaper_driver.py` 封装。
> * 提供 `scripts/install.sh` 来安装依赖和配置 systemd service/timer。
> * 提供 `scripts/run-once.sh` 用于调试，仅运行一次刷新。
> * 在 `docs/ARCHITECTURE.md` 中简要说明数据流（RSS → Article → 布局 → 渲染 → 显示）。
> * 代码中加入必要的日志输出，日志路径在 `config.yml` 中配置。
>
> 请先输出：
>
> 1. 仓库完整目录结构；
> 2. 每个关键文件的代码骨架；
> 3. 然后再逐个补全实现（先从 `config.py` 开始，再到 `rss_sources.py`，依此类推）。

---



[1]: https://www.wired.com/about/rss-feeds/ "RSS Feeds | WIRED"
[2]: https://www.byteplus.com/en/topic/453462?utm_source=chatgpt.com "Top 10 artificial intelligence RSS feeds for tech enthusiasts"
[3]: https://www.artificial-intelligence.blog/rss-feeds?utm_source=chatgpt.com "AI RSS Feeds - AI Blog"
[4]: https://github.com/vishalshar/awesome_ML_AI_RSS_feed?utm_source=chatgpt.com "Awesome curated RSS feed links related to Machine ..."
