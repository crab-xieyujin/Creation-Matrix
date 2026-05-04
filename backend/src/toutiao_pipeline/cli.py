from __future__ import annotations

import argparse
import json
from pathlib import Path

from .articles import fetch_article_from_topic, fetch_article_from_url, load_article
from .config import (
    get_effective_settings,
    load_settings,
    load_toutiao_accounts,
    resolve_toutiao_account,
)
from .generator import find_existing_draft, generate_markdown, render_prompt, save_draft
from .hotlists import fetch_topics, save_topics
from .models import Topic
from .publisher import export_manual_publish_assets, init_account_session, publish_draft
from .scheduler import install_windows_task, pick_next_account, query_windows_task


def _latest_file(path: Path, pattern: str) -> Path:
    files = sorted(path.glob(pattern))
    if not files:
        raise FileNotFoundError(f"未找到文件: {path / pattern}")
    return files[-1]


def _load_topics(path: Path) -> list[Topic]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [Topic(**item) for item in payload]


def _resolve_topic(args: argparse.Namespace, settings: Settings | None = None) -> Topic:
    settings = settings or load_settings()
    topics_path = (
        Path(args.topics_file).resolve()
        if getattr(args, "topics_file", None)
        else _latest_file(settings.output_dir / "topics", "topics-*.json")
    )
    topics = _load_topics(topics_path)
    if args.index >= len(topics):
        raise IndexError(f"index={args.index} 超出范围，当前只有 {len(topics)} 条。")
    return topics[args.index]


def cmd_fetch_topics(args: argparse.Namespace, settings: Settings | None = None) -> Path:
    if settings is None:
        settings = load_settings()
        if getattr(args, "account", None):
            account = resolve_toutiao_account(settings, args.account)
            settings = get_effective_settings(settings, account)
    
    topics = fetch_topics(settings)
    path = save_topics(topics, settings.output_dir)
    print(f"已保存 {len(topics)} 条热点到: {path}")
    return path


def cmd_fetch_article(args: argparse.Namespace, settings: Settings | None = None):
    if settings is None:
        settings = load_settings()
        if getattr(args, "account", None):
            account = resolve_toutiao_account(settings, args.account)
            settings = get_effective_settings(settings, account)

    if args.url:
        article = fetch_article_from_url(settings, args.url)
    else:
        topic = _resolve_topic(args, settings=settings)
        article = fetch_article_from_topic(settings, topic)
    print(f"已保存文章正文到: {article.markdown_path}")
    print(f"元数据文件: {article.metadata_path}")
    print(f"下载图片数: {len(article.image_paths)}")
    return article


def cmd_generate(args: argparse.Namespace, settings: Settings | None = None):
    account_name = None
    if settings is None:
        settings = load_settings()
        if getattr(args, "account", None):
            account = resolve_toutiao_account(settings, args.account)
            account_name = account.name
            settings = get_effective_settings(settings, account)
    
    topic = _resolve_topic(args, settings=settings)
    
    # 哥，废除偷懒逻辑：只要下令 generate，必须重新生成，确保指令更新能生效
    # existing_path = find_existing_draft(settings, topic)
    # if existing_path:
    #     print(f"找到该话题的本地定稿，但为了确保最新指令生效，我们将强制重新生成...")
    #     # 这里不返回，继续往下走生成流程
            
    article = None
    if args.article_file:
        article = load_article(Path(args.article_file).resolve())
    else:
        # 哥，这里我加了自动寻踪逻辑：尝试找一下刚才抓取的正文
        try:
            article_dir = settings.output_dir / "articles"
            # 简单粗暴：找最新的那个或者跟当前索引匹配的（这里先找最新的 article.json 试试）
            article_paths = sorted(article_dir.glob("**/article.json"))
            if article_paths:
                article = load_article(article_paths[-1])
                print(f"自动发现爆款正文素材: {article_paths[-1]}")
        except Exception:
            pass

    prompt = render_prompt(settings.prompt_template, topic, article=article)
    markdown = generate_markdown(settings, prompt)
    draft = save_draft(settings, topic, markdown, article=article, account_name=account_name)
    print(f"已生成草稿: {draft.markdown_path}")
    print(f"元数据文件: {draft.metadata_path}")
    return draft


def cmd_list_accounts(args: argparse.Namespace) -> None:
    settings = load_settings()
    accounts = load_toutiao_accounts(settings)
    for name in sorted(accounts):
        account = accounts[name]
        state = "enabled" if account.enabled else "disabled"
        print(
            f"{account.name}\t{state}\tmode={account.mode}\tuser_data_dir={account.user_data_dir}"
        )


def cmd_init_account(args: argparse.Namespace) -> None:
    settings = load_settings()
    account = resolve_toutiao_account(settings, args.account)
    init_account_session(settings, account)
    print(f"账号 '{account.name}' 的登录态已保存到: {account.user_data_dir}")


def cmd_publish(args: argparse.Namespace, settings: Settings | None = None) -> None:
    settings = settings or load_settings()
    account = resolve_toutiao_account(settings, args.account)
    metadata_path = (
        Path(args.metadata_file).resolve()
        if args.metadata_file
        else _latest_file(settings.output_dir / "drafts", "*.json")
    )
    artifacts = publish_draft(settings, metadata_path, account)
    print(f"已推送到头条后台: {metadata_path}")
    print(f"发布账号: {account.name}")
    print(f"HTML 文件: {artifacts.html_path}")
    print(f"纯文本文件: {artifacts.text_path}")


def cmd_export_manual(args: argparse.Namespace) -> None:
    settings = load_settings()
    metadata_path = (
        Path(args.metadata_file).resolve()
        if args.metadata_file
        else _latest_file(settings.output_dir / "drafts", "*.json")
    )
    artifacts = export_manual_publish_assets(settings, metadata_path)
    print(f"已导出手动发布素材: {artifacts.manual_dir}")
    print(f"HTML 文件: {artifacts.html_path}")
    print(f"纯文本文件: {artifacts.text_path}")
    print(f"汇总 JSON: {artifacts.payload_path}")


def cmd_run(args: argparse.Namespace) -> None:
    settings = load_settings()
    account = resolve_toutiao_account(settings, args.account)
    effective_settings = get_effective_settings(settings, account)
    
    topics_path = cmd_fetch_topics(args, settings=effective_settings)
    args.topics_file = str(topics_path)
    article = None
    if args.fetch_article:
        article = cmd_fetch_article(args, settings=effective_settings)
        args.article_file = str(article.metadata_path)
    draft = cmd_generate(args, settings=effective_settings)
    args.metadata_file = str(draft.metadata_path)
    cmd_publish(args, settings=effective_settings)


def cmd_run_rotating(args: argparse.Namespace) -> None:
    settings = load_settings()
    accounts = load_toutiao_accounts(settings)
    account = pick_next_account(accounts, settings.toutiao_schedule_state)
    args.account = account.name
    cmd_run(args)


def cmd_install_task(args: argparse.Namespace) -> None:
    workdir = Path.cwd().resolve()
    script_path = (workdir / "scripts" / "run_pipeline.ps1").resolve()
    install_windows_task(
        task_name=args.task_name,
        schedule_time=args.time,
        script_path=script_path,
        workdir=workdir,
        topic_index=args.index,
    )
    details = query_windows_task(args.task_name)
    print(details)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Toutiao compliant automation pipeline")
    subparsers = parser.add_subparsers(dest="command", required=True)

    fetch_parser = subparsers.add_parser("fetch-topics", help="抓取热点")
    fetch_parser.add_argument("--account", help="指定账号名（以使用其配置覆盖）")
    fetch_parser.set_defaults(func=cmd_fetch_topics)

    fetch_article_parser = subparsers.add_parser("fetch-article", help="抓取授权来源文章详情")
    fetch_article_parser.add_argument("--url", help="直接指定文章 URL")
    fetch_article_parser.add_argument("--topics-file", help="指定热点文件")
    fetch_article_parser.add_argument("--index", type=int, default=0, help="选择第几条热点")
    fetch_article_parser.add_argument("--account", help="指定账号名（以使用其配置覆盖）")
    fetch_article_parser.set_defaults(func=cmd_fetch_article)

    generate_parser = subparsers.add_parser("generate", help="生成文章草稿")
    generate_parser.add_argument("--topics-file", help="指定热点文件")
    generate_parser.add_argument("--article-file", help="指定文章元数据 JSON")
    generate_parser.add_argument("--index", type=int, default=0, help="选择第几条热点")
    generate_parser.add_argument("--account", help="指定账号名（以使用其配置覆盖）")
    generate_parser.set_defaults(func=cmd_generate)

    list_accounts_parser = subparsers.add_parser("list-accounts", help="查看账号配置")
    list_accounts_parser.set_defaults(func=cmd_list_accounts)

    init_account_parser = subparsers.add_parser("init-account", help="初始化账号登录态")
    init_account_parser.add_argument("--account", help="指定账号名")
    init_account_parser.set_defaults(func=cmd_init_account)

    publish_parser = subparsers.add_parser("publish", help="把草稿推到头条后台")
    publish_parser.add_argument("--metadata-file", help="指定草稿元数据 JSON")
    publish_parser.add_argument("--account", help="指定发布账号")
    publish_parser.set_defaults(func=cmd_publish)

    export_manual_parser = subparsers.add_parser(
        "export-manual",
        help="导出可复制粘贴的手动发布素材",
    )
    export_manual_parser.add_argument("--metadata-file", help="指定草稿元数据 JSON")
    export_manual_parser.set_defaults(func=cmd_export_manual)

    run_parser = subparsers.add_parser("run", help="抓热点 -> 生成草稿 -> 推送后台")
    run_parser.add_argument("--topics-file", help="指定热点文件")
    run_parser.add_argument("--metadata-file", help="指定草稿元数据 JSON")
    run_parser.add_argument("--article-file", help="指定文章元数据 JSON")
    run_parser.add_argument("--index", type=int, default=0, help="选择第几条热点")
    run_parser.add_argument("--account", help="指定发布账号")
    run_parser.add_argument(
        "--fetch-article",
        action="store_true",
        help="先尝试抓取授权来源文章详情",
    )
    run_parser.set_defaults(func=cmd_run)

    rotating_parser = subparsers.add_parser("run-rotating", help="按轮询账号执行整条链路")
    rotating_parser.add_argument("--topics-file", help="指定热点文件")
    rotating_parser.add_argument("--metadata-file", help="指定草稿元数据 JSON")
    rotating_parser.add_argument("--article-file", help="指定文章元数据 JSON")
    rotating_parser.add_argument("--index", type=int, default=0, help="选择第几条热点")
    rotating_parser.add_argument(
        "--fetch-article",
        action="store_true",
        help="先尝试抓取授权来源文章详情",
    )
    rotating_parser.set_defaults(func=cmd_run_rotating)

    task_parser = subparsers.add_parser("install-task", help="安装 Windows 每日定时任务")
    task_parser.add_argument("--task-name", default="ToutiaoPipelineDaily", help="计划任务名称")
    task_parser.add_argument("--time", default="09:00", help="每日执行时间，例如 09:00")
    task_parser.add_argument("--index", type=int, default=0, help="默认热点索引")
    task_parser.set_defaults(func=cmd_install_task)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
