#!/usr/bin/env python3
"""Generate a beginner-friendly reverse-analysis explanation from analyzer outputs."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

from bs4 import BeautifulSoup


TELEMETRY_MARKERS = (
    "arms-retcode",
    "ingest",
    "analytics",
    "stat",
    "track",
    "beacon",
    "sentry",
    "monitor",
    "metrics",
    "gtag",
    "google-analytics",
    "umami",
    "mixpanel",
    "segment",
    "hotjar",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create reverse_explained.md from website-analyzer output folder.",
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        help="Analysis output directory containing data.json and index.html.",
    )
    parser.add_argument(
        "--lang",
        default="auto",
        choices=("auto", "zh", "en"),
        help="Language for explanation (default: auto).",
    )
    parser.add_argument(
        "--user-text",
        default="",
        help="Original user request text for auto language detection.",
    )
    parser.add_argument(
        "--out-file",
        default="reverse_explained.md",
        help="Output markdown filename (default: reverse_explained.md).",
    )
    return parser.parse_args()


def detect_language(lang: str, user_text: str) -> str:
    if lang in {"zh", "en"}:
        return lang
    if re.search(r"[\u4e00-\u9fff]", user_text):
        return "zh"
    return "en"


def read_json(path: Path) -> Dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def read_html(path: Path) -> str:
    if not path.exists():
        return ""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def build_soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html or "", "html.parser")


def attr_blob(soup: BeautifulSoup) -> str:
    values: List[str] = []
    for tag in soup.find_all(True):
        cls = tag.get("class")
        if cls:
            if isinstance(cls, list):
                values.extend(str(x) for x in cls)
            else:
                values.append(str(cls))
        for attr in ("id", "role", "aria-label", "data-testid", "data-test"):
            value = tag.get(attr)
            if value:
                values.append(str(value))
    return " ".join(values).lower()


def count_password_inputs(soup: BeautifulSoup) -> int:
    return len(soup.select("input[type='password']"))


def heading_samples(soup: BeautifulSoup, limit: int = 6) -> List[str]:
    samples: List[str] = []
    for tag in soup.select("h1,h2,h3"):
        text = " ".join(tag.get_text(" ", strip=True).split())
        if text and text not in samples:
            samples.append(text)
        if len(samples) >= limit:
            break
    return samples


def has_any(blob: str, keywords: Iterable[str]) -> bool:
    return any(keyword in blob for keyword in keywords)


def detect_components(html: str) -> List[Dict[str, str]]:
    soup = build_soup(html)
    attrs = attr_blob(soup)
    text_blob = soup.get_text(" ", strip=True).lower()

    nav_count = len(soup.select("header,nav,[role='navigation']"))
    section_count = len(soup.select("section,article,main"))
    button_count = len(soup.select("button,a[role='button'],a.btn,.btn,.button"))
    form_count = len(soup.select("form"))
    image_count = len(soup.select("img,picture source[type*='image']"))
    video_count = len(soup.select("video,source[type*='video']"))
    footer_count = len(soup.select("footer"))
    password_inputs = count_password_inputs(soup)

    components: List[Dict[str, str]] = []

    def add(name_zh: str, name_en: str, evidence_zh: str, evidence_en: str) -> None:
        components.append(
            {
                "name_zh": name_zh,
                "name_en": name_en,
                "evidence_zh": evidence_zh,
                "evidence_en": evidence_en,
            }
        )

    if nav_count > 0 or has_any(attrs, ("nav", "menu", "header", "navbar")):
        add(
            "页头与导航",
            "Header and navigation",
            f"检测到 {nav_count} 个导航容器（header/nav）或导航相关命名。",
            f"Found {nav_count} navigation containers (header/nav) or nav-related naming.",
        )

    if has_any(attrs + " " + text_blob, ("hero", "banner", "slogan", "intro", "landing")):
        add(
            "首屏展示区",
            "Hero/banner section",
            "检测到 hero/banner/intro 等首屏相关标记。",
            "Detected hero/banner/intro signals for a landing section.",
        )

    feature_keyword = has_any(attrs + " " + text_blob, ("feature", "process", "advantage", "solution"))
    if section_count >= 3 or feature_keyword:
        if section_count > 0:
            feature_zh = f"页面包含 {section_count} 个 section/article/main，且存在功能流程类命名线索。"
            feature_en = f"Page has {section_count} section/article/main blocks with feature/process naming signals."
        else:
            feature_zh = "未发现明显 section 标签，但存在功能流程类命名线索。"
            feature_en = "No obvious section tags, but feature/process naming signals are present."
        add(
            "功能介绍模块",
            "Feature/process sections",
            feature_zh,
            feature_en,
        )

    auth_keyword = has_any(attrs + " " + text_blob, ("login", "signin", "signup", "register", "account"))
    if form_count > 0 or password_inputs > 0 or auth_keyword:
        if form_count > 0 or password_inputs > 0:
            auth_zh = f"检测到 {form_count} 个表单与 {password_inputs} 个密码输入，存在账号入口信号。"
            auth_en = f"Detected {form_count} forms and {password_inputs} password inputs, indicating auth-entry signals."
        else:
            auth_zh = "未检测到明显登录表单，但存在登录/注册相关关键词。"
            auth_en = "No explicit auth forms detected, but login/signup-related keywords are present."
        add(
            "登录/注册相关模块",
            "Authentication section",
            auth_zh,
            auth_en,
        )

    if has_any(attrs + " " + text_blob, ("price", "pricing", "plan", "package", "subscription", "billing", "¥", "$")):
        add(
            "价格/套餐模块",
            "Pricing/plans section",
            "检测到价格或套餐相关关键词（price/plan/subscription 等）。",
            "Detected pricing/plan/subscription-related keywords.",
        )

    if image_count >= 8 or has_any(attrs + " " + text_blob, ("gallery", "portfolio", "showcase", "case")):
        add(
            "图片展示模块",
            "Gallery/showcase section",
            f"检测到较多图片资源（{image_count} 个）或展示类命名。",
            f"Detected many image resources ({image_count}) or showcase-related naming.",
        )

    if has_any(attrs + " " + text_blob, ("swiper", "carousel", "slider")):
        add(
            "轮播组件",
            "Carousel/slider",
            "检测到 swiper/carousel/slider 相关标记。",
            "Detected swiper/carousel/slider markers.",
        )

    if has_any(attrs + " " + text_blob, ("faq", "question", "answer", "support", "help")):
        add(
            "常见问题/帮助模块",
            "FAQ/help section",
            "检测到 FAQ/帮助相关关键词。",
            "Detected FAQ/help-related keywords.",
        )

    if footer_count > 0 or has_any(attrs + " " + text_blob, ("footer", "contact", "email", "phone", "wechat")):
        add(
            "页脚与联系信息",
            "Footer/contact section",
            "检测到 footer 或联系信息相关标记。",
            "Detected footer or contact-related markers.",
        )

    if video_count > 0:
        add(
            "视频内容模块",
            "Video/media section",
            f"检测到 {video_count} 个视频资源标记。",
            f"Detected {video_count} video/media resource markers.",
        )

    return components


def split_apis(api_endpoints: List[Dict]) -> Tuple[List[str], List[str]]:
    core: List[str] = []
    telemetry: List[str] = []

    for endpoint in api_endpoints:
        url = str(endpoint.get("url", "")).strip()
        if not url:
            continue
        lowered = url.lower()
        if any(marker in lowered for marker in TELEMETRY_MARKERS):
            telemetry.append(url)
        else:
            core.append(url)

    # Deduplicate while preserving order
    def dedup(items: List[str]) -> List[str]:
        seen = set()
        result = []
        for item in items:
            if item not in seen:
                seen.add(item)
                result.append(item)
        return result

    return dedup(core), dedup(telemetry)


def format_size(size_bytes: int) -> str:
    size = float(size_bytes or 0)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} PB"


def build_markdown(data: Dict, html: str, output_dir: Path, lang: str) -> str:
    metadata = data.get("metadata", {})
    tech_stack = data.get("tech_stack", {})
    api_summary = data.get("api_summary", {})
    api_endpoints = data.get("api_endpoints", [])
    resources = data.get("resources", {})
    stats = resources.get("statistics", {})
    by_type = stats.get("by_type", {})
    components = detect_components(html)
    headings = heading_samples(build_soup(html))
    core_apis, telemetry_apis = split_apis(api_endpoints)

    url = metadata.get("target_url") or "unknown"
    frameworks = tech_stack.get("frontend_frameworks", [])
    libraries = tech_stack.get("javascript_libraries", [])
    api_total = api_summary.get("total") or len(api_endpoints)
    total_resources = resources.get("total_resources") or 0
    total_size = stats.get("total_size") or 0

    if lang == "zh":
        lines: List[str] = [
            "# 网站逆向解释（小白版）",
            "",
            "## 1. 这次逆向做到了什么",
            f"- 目标网站：`{url}`",
            "- 已抓取网页运行时内容（HTML、CSS、JS、网络请求），并生成结构化分析报告。",
            f"- 识别到前端技术：{', '.join(frameworks) if frameworks else '未明显识别'}。",
            f"- 共发现 API 端点：`{api_total}` 个。",
            f"- 下载资源：`{total_resources}` 个，合计约 `{format_size(total_size)}`。",
            "",
            "## 2. 用普通话解释：这代表什么",
            "- 这不是拿到了网站后台源码，而是对“浏览器里真实加载出来的前端”做了解构。",
            "- 你可以把它理解为：把页面拆成了零件（样式、脚本、请求），再推断网站怎么运作。",
            "- 这能帮助你看清页面结构、技术选型、以及它和后端接口怎么通信。",
            "",
            "## 3. 逆向到的网页组件（推断）",
        ]
        if components:
            for component in components:
                lines.append(f"- **{component['name_zh']}**：{component['evidence_zh']}")
        else:
            lines.append("- 未检测到明显的标准组件信号，建议开启 `--wait-spa` 后重跑。")

        lines.extend(
            [
                "",
                "## 4. API 类型说明",
                f"- 业务接口（更可能和产品功能相关）：`{len(core_apis)}` 个。",
            ]
        )
        for api in core_apis[:6]:
            lines.append(f"  - `{api}`")
        lines.append(f"- 埋点/统计接口（更可能是监控或日志上报）：`{len(telemetry_apis)}` 个。")
        for api in telemetry_apis[:6]:
            lines.append(f"  - `{api}`")

        lines.extend(
            [
                "",
                "## 5. 技术栈（简版）",
                f"- 前端框架：{', '.join(frameworks) if frameworks else '未明显识别'}",
                f"- JavaScript 库：{', '.join(libraries) if libraries else '未明显识别'}",
                f"- 资源类型：{', '.join(sorted(by_type.keys())) if by_type else '无'}",
                "",
                "## 6. 页面标题线索",
            ]
        )
        if headings:
            for heading in headings:
                lines.append(f"- {heading}")
        else:
            lines.append("- 未提取到明显标题文本。")

        lines.extend(
            [
                "",
                "## 7. 输出文件",
                f"- `report.md`：技术报告（开发向）",
                f"- `data.json`：结构化原始结果（适合二次处理）",
                f"- `index.html`：抓取到的页面 HTML",
                f"- `network_data.json`：请求响应记录",
                f"- `manifest.json`：下载资源清单",
                f"- `reverse_explained.md`：本文件（小白友好解释）",
                "",
                "## 8. 边界与注意事项",
                "- 组件识别是基于页面结构和命名规则推断，不等于拿到完整源码工程。",
                "- SPA 网站若未完全渲染，组件识别会不完整；可加 `--wait-spa --delay 3`。",
                f"- 结果目录：`{output_dir}`",
                "",
            ]
        )
        return "\n".join(lines)

    lines = [
        "# Website Reverse Analysis (Beginner-Friendly)",
        "",
        "## 1. What Was Successfully Reversed",
        f"- Target site: `{url}`",
        "- Captured runtime frontend artifacts (HTML, CSS, JS, network requests) and structured reports.",
        f"- Detected frontend stack: {', '.join(frameworks) if frameworks else 'not clearly detected'}.",
        f"- Discovered API endpoints: `{api_total}`.",
        f"- Downloaded assets: `{total_resources}` files, about `{format_size(total_size)}` total.",
        "",
        "## 2. Plain-Language Meaning",
        "- This is not backend source-code extraction.",
        "- It reverse-engineers what the browser actually loads and executes.",
        "- Think of it as disassembling page building blocks and communication paths.",
        "",
        "## 3. Reconstructed Page Components (Inferred)",
    ]
    if components:
        for component in components:
            lines.append(f"- **{component['name_en']}**: {component['evidence_en']}")
    else:
        lines.append("- No strong component signals detected; rerun with `--wait-spa` for SPA-heavy pages.")

    lines.extend(
        [
            "",
            "## 4. API Breakdown",
            f"- Likely business APIs: `{len(core_apis)}`.",
        ]
    )
    for api in core_apis[:6]:
        lines.append(f"  - `{api}`")
    lines.append(f"- Likely telemetry/tracking APIs: `{len(telemetry_apis)}`.")
    for api in telemetry_apis[:6]:
        lines.append(f"  - `{api}`")

    lines.extend(
        [
            "",
            "## 5. Stack Snapshot",
            f"- Frontend frameworks: {', '.join(frameworks) if frameworks else 'not clearly detected'}",
            f"- JavaScript libraries: {', '.join(libraries) if libraries else 'not clearly detected'}",
            f"- Resource categories: {', '.join(sorted(by_type.keys())) if by_type else 'none'}",
            "",
            "## 6. Heading Clues",
        ]
    )
    if headings:
        for heading in headings:
            lines.append(f"- {heading}")
    else:
        lines.append("- No obvious heading text extracted.")

    lines.extend(
        [
            "",
            "## 7. Output Files",
            "- `report.md`: Technical report (developer-facing)",
            "- `data.json`: Structured raw results",
            "- `index.html`: Captured page HTML",
            "- `network_data.json`: Request/response logs",
            "- `manifest.json`: Downloaded resource inventory",
            "- `reverse_explained.md`: This beginner-friendly explanation",
            "",
            "## 8. Limits and Notes",
            "- Component detection is inference from runtime structure and naming patterns.",
            "- SPA pages may require `--wait-spa --delay 3` to improve completeness.",
            f"- Output directory: `{output_dir}`",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir).expanduser().resolve()
    if not output_dir.exists():
        print(f"Output directory not found: {output_dir}")
        return 1

    data = read_json(output_dir / "data.json")
    html = read_html(output_dir / "index.html")
    language = detect_language(args.lang, args.user_text)

    markdown = build_markdown(data, html, output_dir, language)

    out_path = output_dir / args.out_file
    out_path.write_text(markdown, encoding="utf-8")
    print(f"Generated: {out_path}")
    print(f"Language: {language}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
