#!/usr/bin/env python3
"""
网站前端逆向工程工具
Website Frontend Analyzer - A tool for analyzing website frontend code and tech stack
"""

import argparse
import asyncio
import sys
from pathlib import Path
from datetime import datetime


def create_parser():
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        description='网站前端逆向工程工具 - 分析网站技术栈、组件结构和API接口',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  %(prog)s --url https://example.com --output ./output
  %(prog)s --url https://reactjs.org --wait-spa
  %(prog)s --url https://example.com --download-only --delay 2
  %(prog)s --url https://example.com --analyze-only
  %(prog)s --url https://example.com --quick-scan
        """
    )

    # 必需参数
    parser.add_argument(
        '--url',
        required=True,
        help='目标网站URL (必需)'
    )

    # 输出配置
    parser.add_argument(
        '--output',
        default='./output',
        help='输出目录 (默认: ./output)'
    )

    # 功能选项
    parser.add_argument(
        '--download-only',
        action='store_true',
        help='仅下载资源，不进行分析'
    )

    parser.add_argument(
        '--analyze-only',
        action='store_true',
        help='仅生成报告，不下载资源 (需要已有资源)'
    )

    parser.add_argument(
        '--quick-scan',
        action='store_true',
        help='快速扫描，仅获取基本信息'
    )

    # SPA 支持
    parser.add_argument(
        '--wait-spa',
        action='store_true',
        help='等待SPA页面完全渲染'
    )

    # 性能参数
    parser.add_argument(
        '--delay',
        type=int,
        default=2,
        help='页面加载后等待时间/秒 (默认: 2)'
    )

    parser.add_argument(
        '--timeout',
        type=int,
        default=30000,
        help='页面加载超时/毫秒 (默认: 30000)'
    )

    # 调试选项
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='详细模式，显示调试信息'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='测试模式，仅初始化浏览器，不下载'
    )

    parser.add_argument(
        '--allow-external-resources',
        action='store_true',
        help='允许下载外部域名资源'
    )

    parser.add_argument(
        '--mirror',
        action='store_true',
        help='生成离线可还原的镜像文件'
    )

    parser.add_argument(
        '--mirror-depth',
        type=int,
        default=2,
        help='离线镜像资源递归深度 (默认: 2)'
    )

    parser.add_argument(
        '--export-md',
        action='store_true',
        help='导出页面内容为 Markdown'
    )

    return parser


async def main():
    """主入口函数"""
    parser = create_parser()
    args = parser.parse_args()

    # 验证参数
    if args.download_only and args.analyze_only:
        print("❌ 错误: --download-only 和 --analyze-only 不能同时使用")
        sys.exit(1)

    if args.quick_scan and (args.download_only or args.analyze_only):
        print("❌ 错误: --quick-scan 不能与 --download-only 或 --analyze-only 同时使用")
        sys.exit(1)

    # 显示欢迎信息
    print("=" * 80)
    print("🔍 网站前端逆向工程工具")
    print("=" * 80)
    print(f"📍 目标URL: {args.url}")
    print(f"📁 输出目录: {args.output}")
    print(f"⏱️  延迟设置: {args.delay}秒")
    print(f"🔄 SPA支持: {'开启' if args.wait_spa else '关闭'}")
    print(f"🌐 外部资源: {'允许' if args.allow_external_resources else '仅同域'}")
    print(f"🧩 离线镜像: {'开启' if args.mirror else '关闭'}")
    if args.quick_scan:
        print(f"⚡ 模式: 快速扫描")
    elif args.download_only:
        print(f"⚡ 模式: 仅下载")
    elif args.analyze_only:
        print(f"⚡ 模式: 仅分析")
    else:
        print(f"⚡ 模式: 完整分析")
    print("=" * 80)

    # 初始化输出目录
    output_path = Path(args.output)
    output_path.mkdir(parents=True, exist_ok=True)

    # 测试模式
    if args.dry_run:
        print("\n🧪 测试模式 - 框架初始化检查\n")
        try:
            from analyzer.core.browser import BrowserManager
            print("✅ BrowserManager 导入成功")
        except ImportError as e:
            print(f"❌ BrowserManager 导入失败: {e}")
            sys.exit(1)

        try:
            from analyzer.core.analyzer import WebsiteAnalyzer
            print("✅ WebsiteAnalyzer 导入成功")
        except ImportError as e:
            print(f"❌ WebsiteAnalyzer 导入失败: {e}")
            sys.exit(1)

        print("\n✅ 框架测试完成!")
        return

    # 导入分析器模块
    try:
        from analyzer.core.analyzer import WebsiteAnalyzer

        # 创建分析器实例
        analyzer = WebsiteAnalyzer(verbose=args.verbose)

        # 执行分析
        start_time = datetime.now()
        print(f"\n🚀 开始分析...")
        print(f"   开始时间: {start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")

        if args.quick_scan:
            # 快速扫描
            result = await analyzer.quick_scan(
                url=args.url,
                timeout=args.timeout
            )
        else:
            # 完整分析
            result = await analyzer.analyze(
                url=args.url,
                output_dir=args.output,
                wait_spa=args.wait_spa,
                delay=args.delay,
                timeout=args.timeout,
                download_only=args.download_only,
                analyze_only=args.analyze_only,
                allow_external_resources=args.allow_external_resources,
                mirror=args.mirror,
                mirror_depth=args.mirror_depth,
                export_md=args.export_md
            )

        # 显示结果
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        print("\n" + "=" * 80)
        print("✅ 分析完成!")
        print("=" * 80)
        print(f"⏱️  耗时: {duration:.2f} 秒")
        print(f"📊 状态: {result.get('status', 'unknown')}")

        if result.get('status') == 'success':
            print("\n📝 输出文件:")

            if 'report_markdown' in result:
                print(f"   📄 Markdown 报告: {result['report_markdown']}")

            if 'report_json' in result:
                print(f"   📄 JSON 报告: {result['report_json']}")

            if result.get('page_markdown'):
                print(f"   📄 页面 Markdown: {result['page_markdown']}")

            if 'html_file' in result:
                print(f"   🌐 HTML 文件: {result['html_file']}")

            if result.get('offline_html'):
                print(f"   🧩 离线镜像: {result['offline_html']}")

            if 'manifest' in result:
                print(f"   📦 资源清单: {result['manifest']}")

            if 'tech_stack' in result:
                tech_stack = result['tech_stack']
                print("\n🔧 检测到的技术栈:")
                if tech_stack.get('frontend_frameworks'):
                    print(f"   前端框架: {', '.join(tech_stack['frontend_frameworks'])}")
                if tech_stack.get('css_frameworks'):
                    print(f"   CSS 框架: {', '.join(tech_stack['css_frameworks'])}")
                if tech_stack.get('javascript_libraries'):
                    print(f"   JavaScript 库: {', '.join(tech_stack['javascript_libraries'])}")

            if 'api_summary' in result and result['api_summary'].get('total_endpoints'):
                print(f"\n🌐 API 端点: {result['api_summary']['total_endpoints']} 个")

            if 'downloaded_count' in result:
                print(f"📦 下载资源: {result['downloaded_count']} 个")

        elif result.get('status') == 'error':
            print(f"\n❌ 错误: {result.get('error', '未知错误')}")

        print("\n" + "=" * 80)

    except ImportError as e:
        print(f"\n❌ 模块导入失败: {e}")
        print("\n请确保已安装所有依赖:")
        print("  pip install -r requirements.txt")
        print("\n并已安装 Playwright 浏览器:")
        print("  playwright install chromium")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⏹️  用户中断操作")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 未预期错误: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⏹️  用户中断操作")
        sys.exit(0)
