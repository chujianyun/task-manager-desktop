#!/usr/bin/env python3
"""生成官网的 /docs/ 与 /releases/ 页面：复用首页的 head 主题脚本、导航与页脚，避免三份重复维护。

用法：python3 scripts/build-site-pages.py
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent / "website"
index = (ROOT / "index.html").read_text(encoding="utf-8")

theme_script = re.search(r"    <script>\n      \(\(\) => \{.*?</script>\n", index, re.S).group(0)
nav = re.search(r"    <nav class=\"site-nav-bar\" id=\"nav\">.*?</nav>\n", index, re.S).group(0)
footer = re.search(r"    <footer>.*?</footer>\n", index, re.S).group(0)
version = re.search(r'id="nav-version">v([^<]+)<', index).group(1)


def page_nav(sub, active):
    n = nav.replace('href="#top" aria-label="Task Manager 首页"', 'href="/" aria-label="返回 Task Manager 首页"')
    n = n.replace(
        "<span>Task Manager</span>\n",
        f'<span>Task Manager</span>\n          <span class="brand-sep" aria-hidden="true">|</span>\n          <span class="brand-sub">{sub}</span>\n',
        1,
    )
    n = n.replace('src="./icon.png"', 'src="/icon.png"')
    n = n.replace('<a href="#preview">界面预览</a>', '<a href="/">首页</a>')
    n = n.replace('<a href="#features">功能</a>\n', "")
    n = n.replace('href="#contact"', 'href="/#contact"').replace('href="#downloads"', 'href="/#downloads"')
    n = n.replace(f'<a href="{active}">', f'<a href="{active}" class="is-active" aria-current="page">')
    return n


def page_footer():
    f = footer.replace('href="#downloads"', 'href="/#downloads"').replace('href="#contact"', 'href="/#contact"')
    return f.replace('<a href="/docs/">使用指南</a>', '<a href="/">首页</a>\n          <a href="/docs/">使用指南</a>', 1)


def head(title, desc, canonical):
    return f"""<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{title}</title>
    <meta name="description" content="{desc}" />
    <link rel="canonical" href="https://task.wumingai.xyz{canonical}" />
    <meta name="color-scheme" content="light dark" />
    <meta name="theme-color" content="#fafafa" />
{theme_script}    <link rel="icon" type="image/png" href="/icon.png" />
    <link rel="stylesheet" href="/styles.css?v=20261219-1" />
    <link rel="stylesheet" href="/docs.css?v=20261219-1" />
    <link rel="stylesheet" href="/site.css?v=20261219-1" />
  </head>
  <body>
"""


TAIL = """
    <script src="/app.js?v=20261219-1" defer></script>
  </body>
</html>
"""

# --------------------------------------------------------------------------- #
# /docs/
# --------------------------------------------------------------------------- #
sections = [
    ("install", "1 · 下载与安装"),
    ("first-launch", "2 · 首次打开提示"),
    ("basics", "3 · 三分钟上手"),
    ("calendar", "4 · 日历与节假日"),
    ("sync", "5 · iCloud 多设备同步"),
    ("agent", "6 · 让 AI 助手管理待办"),
    ("data", "7 · 数据与备份"),
]
sub_links = "\n".join(
    f'              <li><a href="#{sid}"{" class=\"is-current\"" if i == 0 else ""}>{label}</a></li>'
    for i, (sid, label) in enumerate(sections)
)

docs_body = f"""
    <div class="toc-bar">
      <div class="toc-bar-inner">
        <button type="button" class="toc-trigger" id="toc-open-btn" aria-expanded="false" aria-controls="doc-sidebar">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h10M4 17h13" /></svg>
          <span>文档目录</span>
        </button>
        <span class="toc-current-label">使用指南</span>
      </div>
    </div>

    <div class="toc-scrim" id="toc-scrim"></div>

    <main class="doc-shell">
      <aside class="doc-sidebar" id="doc-sidebar" aria-label="文档目录">
        <div class="doc-sidebar-head">
          <p class="toc-h">文档</p>
          <button type="button" class="toc-close" id="toc-close-btn" aria-label="关闭目录">✕</button>
        </div>
        <ul class="doc-nav-list">
          <li>
            <a class="doc-nav-page is-active" href="/docs/" aria-current="page">使用指南</a>
            <ul class="doc-sub-list">
{sub_links}
            </ul>
          </li>
        </ul>
        <div class="doc-sidebar-divider"></div>
        <ul class="doc-nav-list">
          <li><a class="doc-nav-page" href="/releases/">版本发布记录</a></li>
          <li><a class="doc-nav-page" href="/#downloads">下载安装包</a></li>
          <li><a class="doc-nav-page" href="/#faq">常见问题</a></li>
        </ul>
      </aside>

      <article class="doc-article">
        <p class="eyebrow">文档 · 指南</p>
        <h1>使用指南</h1>
        <p class="doc-lede">
          Task Manager 是一款跑在你自己电脑上的待办软件：用看板管理任务进度，用日历安排时间，把大事拆成小任务逐个勾掉。不需要注册账号，任务数据保存在本机。
        </p>

        <div class="concept-grid">
          <div class="concept-card">
            <h3>任务类型</h3>
            <p>顶部的「工作 / 学习 / 日常」就是任务类型，可以新增、改名、拖动排序，每个类型下的任务单独管理。</p>
          </div>
          <div class="concept-card">
            <h3>任务状态</h3>
            <p>待办、进行中、完成、已取消四种状态对应看板的四列，卡片颜色各不相同，拖到哪一列就是哪种状态。</p>
          </div>
          <div class="concept-card">
            <h3>小任务</h3>
            <p>每个任务可以添加若干小任务，勾选后进度比例自动更新，卡片上直接显示「完成数 / 总数」。</p>
          </div>
          <div class="concept-card">
            <h3>本地数据库</h3>
            <p>所有任务保存在本机 SQLite 数据库里；命令行工具读写的是同一个文件，改动后桌面端会自动刷新。</p>
          </div>
        </div>

        <h2 id="install">1 · 下载与安装</h2>
        <p>打开官网 <a class="inline-link" href="/#downloads">下载客户端</a> 区域，页面会自动识别你的系统和芯片并推荐对应版本。</p>
        <div class="table-wrap">
          <table class="doc-table">
            <thead><tr><th>系统与芯片</th><th>安装包</th><th>适用设备</th></tr></thead>
            <tbody>
              <tr><td>macOS（Apple 芯片）</td><td><code>.dmg</code></td><td>M1 / M2 / M3 / M4 等 Apple 芯片 Mac，打开后拖进「应用程序」</td></tr>
              <tr><td>macOS（Intel）</td><td><code>.dmg</code></td><td>Intel 处理器的 Mac</td></tr>
              <tr><td>Windows x64</td><td><code>.exe</code> 安装包</td><td>绝大多数 Intel / AMD 处理器的 Windows 电脑</td></tr>
              <tr><td>Windows ARM64</td><td><code>.exe</code> 安装包</td><td>高通骁龙 X、Surface Pro X 等 ARM 设备</td></tr>
            </tbody>
          </table>
        </div>

        <h2 id="first-launch">2 · 首次打开提示</h2>
        <p>安装包是个人开发的未签名版本，第一次打开时系统会弹出安全提醒，放行一次即可。</p>
        <h3>macOS</h3>
        <p>如果提示「无法验证开发者」或「已损坏，无法打开」，打开「终端」，粘贴并执行：</p>
        <div class="install">
          <code>xattr -cr "/Applications/Task Manager Desktop.app"</code>
          <button type="button" class="copy copy-btn" data-copy='xattr -cr "/Applications/Task Manager Desktop.app"'>复制</button>
        </div>
        <h3>Windows</h3>
        <p>如果弹出蓝色的 SmartScreen 提示，点「<strong>更多信息</strong>」，再点「<strong>仍要运行</strong>」继续安装。</p>

        <h2 id="basics">3 · 三分钟上手</h2>
        <div class="step-list">
          <div class="step-row">
            <span class="step-badge">1</span>
            <div>
              <h3>选一个类型，新建任务</h3>
              <p>在顶部选择「工作」等任务类型，点「新增任务」，填好名称即可保存。开始日期默认是今天，也可以补充结束时间、地点、关联人员和详细内容。</p>
            </div>
          </div>
          <div class="step-row">
            <span class="step-badge">2</span>
            <div>
              <h3>拆成小任务</h3>
              <p>在任务详情里输入小任务名称后按回车添加。做完一项就勾一项，卡片上的进度会自动更新。</p>
            </div>
          </div>
          <div class="step-row">
            <span class="step-badge">3</span>
            <div>
              <h3>拖动卡片更新状态</h3>
              <p>开始做了就把卡片拖到「进行中」，做完拖到「已完成」；同一列里上下拖动可以调整优先顺序。结束日期过去两天还没处理的待办和进行中任务，会被自动归到「已完成」。</p>
            </div>
          </div>
        </div>
        <div class="callout">
          <p class="callout-title">小技巧</p>
          <p>关联人员录入一次就会被记住，下次点一下就能选；填了地点的任务，点地点可以直接在系统地图中搜索。任务也可以随时改到其他类型下。</p>
        </div>

        <h2 id="calendar">4 · 日历与节假日</h2>
        <p>切换到「任务日历」可以按月查看所有任务，双击空白日期直接在这一天新建任务，点某一天可以放大查看当天的全部安排。已取消的任务不会出现在日历里。</p>
        <p>打开「设置 → 中国法定节假日」，点「一键更新」即可下载最新的节假日与调休数据（来自开源项目 holiday-cn），也可以从 JSON 文件导入。日历会标出法定假日和调休上班日。</p>
        <p>在 Mac 上，新建或修改的事项还会写入 macOS 系统日历，第一次使用时系统会询问是否允许访问日历。</p>

        <h2 id="sync">5 · iCloud 多设备同步（macOS）</h2>
        <p>在「设置 → 多设备同步」中打开 iCloud 同步后，登录同一 Apple ID 的多台 Mac 会自动同步任务、任务类型和常用联系人。</p>
        <ul>
          <li>每台 Mac 仍使用本地数据库，断网时照常编辑，联网后自动合并；也可以点「立即同步」。</li>
          <li>同一条记录发生冲突时保留较新的修改；删除的记录不会被旧设备重新带回。</li>
          <li>同步文件位于 <code>iCloud Drive/Task Manager Desktop</code>，不会把数据库文件直接放进云盘。</li>
          <li>开机自动启动属于单台 Mac 的设置，不参与同步。</li>
        </ul>
        <p>使用前请在「系统设置 → Apple ID → iCloud」中打开 iCloud Drive。</p>

        <h2 id="agent">6 · 让 AI 助手管理待办</h2>
        <p>
          <a class="inline-link" href="https://github.com/WatchaAI/task-manager-cli" target="_blank" rel="noopener noreferrer">Task Manager CLI</a>
          是配套的命令行工具，和桌面端读写同一个数据库。用 CLI 修改任务后，桌面端会自动刷新。
        </p>
        <pre class="doc-code"><code>task-manager list
task-manager add "写周报" --type 工作 --person 张三 --subtask 列提纲 --subtask 补数据
task-manager start 1
task-manager done 1
task-manager board --type 工作</code></pre>
        <p>
          给 Codex、Claude Code 等支持 Skill 的 AI 助手安装
          <a class="inline-link" href="https://github.com/WatchaAI/task-manager-skill" target="_blank" rel="noopener noreferrer">Task Manager Skill</a>
          后，助手会自动安装 CLI、找到数据库，你只需要用一句话描述要做的事。
        </p>

        <h2 id="data">7 · 数据与备份</h2>
        <div class="table-wrap">
          <table class="doc-table">
            <thead><tr><th>系统</th><th>数据库位置</th></tr></thead>
            <tbody>
              <tr><td>macOS</td><td><code>~/Library/Application Support/task-manager-desktop/tasks.sqlite</code></td></tr>
              <tr><td>Windows</td><td><code>%APPDATA%\\task-manager-desktop\\tasks.sqlite</code></td></tr>
            </tbody>
          </table>
        </div>
        <p>退出软件后复制这个文件即可完成备份；覆盖安装新版本不会影响已有数据。软件只在你点「一键更新节假日」时联网下载公开的节假日数据，没有任何开发者服务器。</p>
      </article>
    </main>
"""

(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs" / "index.html").write_text(
    head(
        "使用指南 · Task Manager",
        "Task Manager 使用指南：下载安装、首次打开、看板与小任务、日历与节假日、iCloud 多设备同步、AI 助手命令行与数据备份。",
        "/docs/",
    )
    + page_nav("使用指南", "/docs/")
    + docs_body
    + page_footer()
    + TAIL,
    encoding="utf-8",
)

# --------------------------------------------------------------------------- #
# /releases/
# --------------------------------------------------------------------------- #
GH = "https://github.com/chujianyun/task-manager-desktop"
releases = [
    (
        version,
        "2026-12-19",
        "日历、iCloud 同步与节假日，首个官网版本",
        "从 0.1 的单一看板成长为看板 + 日历的完整待办工具，并首次提供 macOS（Apple 芯片 / Intel）与 Windows（x64 / ARM64）安装包。",
        [
            ("新增", [
                "<strong>任务日历</strong>：按月查看任务，双击日期新建，点某一天放大查看；过去的周和空周自动收窄。",
                "<strong>中国法定节假日</strong>：日历标出法定假日与调休上班日，支持一键在线更新或从 JSON 导入。",
                "<strong>iCloud 多设备同步</strong>：登录同一 Apple ID 的 Mac 之间同步任务、类型和常用联系人，离线可编辑、联网自动合并。",
                "<strong>写入 macOS 系统日历</strong>：新建和修改的事项同步到系统日历。",
                "<strong>地点与关联人员</strong>：地点一键在地图中打开；联系人录入一次即可快捷选择。",
                "<strong>已取消状态</strong>、任务改类型、任务类型拖动排序、开机自动启动。",
                "结束日期已过两天仍未完成的任务自动归为已完成。",
            ]),
            ("体验与修复", [
                "已完成任务视觉弱化，看板更聚焦；修复日历事件重复、日期更新顺序等问题。",
                "新增 macOS 应用图标与官网，安装包同步发布到官网与 GitHub Releases。",
            ]),
        ],
    ),
    ("0.1.2", "2026-06-12", "命令行改动自动刷新", "桌面端可以感知外部程序对数据库的修改。", [("新增", ["命令行或其他程序写入同一个数据库后，桌面端自动刷新，也可以手动刷新。"])]),
    ("0.1.1", "2026-06-10", "修复原生模块构建", "修正 SQLite 原生模块的重建脚本。", [("修复", ["修复 better-sqlite3 在 Node 与 Electron 之间切换时的构建脚本问题。"])]),
    ("0.1.0", "2026-06-09", "首个版本", "本地任务看板的第一个可用版本。", [("新增", ["任务新增、编辑、删除；状态看板与跨列拖拽排序。", "子任务清单与完成比例；任务类型管理；SQLite 本地持久化。"])]),
]

entries = []
for i, (ver, date, title, summary, groups) in enumerate(releases):
    latest = i == 0
    group_html = "\n".join(
        f"""            <div class="change-group">
              <span class="change-label">{label}</span>
              <ul class="change-list">
{chr(10).join(f'                <li>{item}</li>' for item in items)}
              </ul>
            </div>"""
        for label, items in groups
    )
    dl = '\n            <div class="release-downloads" id="latest-release-downloads"></div>' if latest else ""
    entries.append(
        f"""        <article class="release-entry{' is-latest' if latest else ''}" id="v{ver}">
          <div class="release-aside">
            <div class="release-ver-row">
              <a class="release-ver" href="#v{ver}">v{ver}</a>{'<span class="release-badge">最新版</span>' if latest else ''}
            </div>
            <time class="release-date" datetime="{date}">{date}</time>
            <a class="release-gh-link" href="{GH}/releases/tag/v{ver}" target="_blank" rel="noopener noreferrer">GitHub Release ↗</a>
          </div>
          <div class="release-body">
            <h2 class="release-title">{title}</h2>
            <p class="release-summary">{summary}</p>
{group_html}{dl}
          </div>
        </article>"""
    )

releases_body = f"""
    <main class="releases-shell">
      <header class="releases-header">
        <p class="eyebrow">更新日志 · Changelog</p>
        <h1>版本发布，<span>每次迭代都可追溯。</span></h1>
        <p class="lede">按时间倒序记录 Task Manager 的发布历史。安装包同时提供官网高速下载与 GitHub Releases。</p>
        <div class="releases-actions">
          <a class="btn small" href="/#downloads">下载最新版</a>
          <a class="btn small ghost" href="{GH}/releases" target="_blank" rel="noopener noreferrer">GitHub Releases ↗</a>
        </div>
      </header>

      <div class="release-list">
{chr(10).join(entries)}
      </div>
    </main>
"""

(ROOT / "releases").mkdir(exist_ok=True)
(ROOT / "releases" / "index.html").write_text(
    head(
        "版本发布 · Task Manager",
        "Task Manager 历史版本发布记录与更新日志，包含新增功能、体验优化、问题修复与安装包下载入口。",
        "/releases/",
    )
    + page_nav("版本发布", "/releases/")
    + releases_body
    + page_footer()
    + TAIL,
    encoding="utf-8",
)
print("generated docs/index.html and releases/index.html")
