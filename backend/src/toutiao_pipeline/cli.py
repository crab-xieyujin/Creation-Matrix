from __future__ import annotations

import argparse
import json
import sys
import tempfile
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
from .scheduler_v2 import run_loop, stop_loop
from .task_status import write_task_status
from .db import (
    save_topics_to_db,
    get_next_topic_for_account,
    mark_topic_as_consumed,
)

_GLOBAL_LOCK_FILE = None


def acquire_global_lock() -> None:
    global _GLOBAL_LOCK_FILE
    lock_path = Path(tempfile.gettempdir()) / "toutiao_pipeline.lock"
    try:
        if sys.platform == "win32":
            import msvcrt
            _GLOBAL_LOCK_FILE = open(lock_path, "w")
            msvcrt.locking(_GLOBAL_LOCK_FILE.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            _GLOBAL_LOCK_FILE = open(lock_path, "w")
            fcntl.flock(_GLOBAL_LOCK_FILE, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except Exception:
        print("\n[系统拦截] 检测到当前流水线正在后台执行（文件锁已被占用）。")
        print("为防止浏览器崩溃和数据库死锁，本次任务已自动退出。请稍后再试。\n")
        sys.exit(0)


def _latest_file(path: Path, pattern: str) -> Path:
    files = sorted(path.glob(pattern))
    if not files:
        raise FileNotFoundError(f"未找到文件: {path / pattern}")
    return files[-1]


def _load_topics(path: Path) -> list[Topic]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [Topic(**item) for item in payload]


def cmd_fetch_topics(args: argparse.Namespace, *, settings: Settings | None = None) -> Path:
    acquire_global_lock()
    if settings is None:
        settings = load_settings()
        if getattr(args, "account", None):
            account = resolve_toutiao_account(settings, args.account)
            settings = get_effective_settings(settings, account)
    
    topics = fetch_topics(settings)
    path = save_topics(topics, settings.output_dir)
    
    # 将抓取的话题注入 SQLite 话题池数据库
    db_count = save_topics_to_db(settings.toutiao_db_file, topics, default_source_type="daily_channel")
    print(f"已保存 {len(topics)} 条热点到: {path}，入库/去重新增: {db_count} 条。")
    return path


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


def cmd_fetch_article(args: argparse.Namespace, settings: Settings | None = None, topic: Topic | None = None):
    if settings is None:
        settings = load_settings()
        if getattr(args, "account", None):
            account = resolve_toutiao_account(settings, args.account)
            settings = get_effective_settings(settings, account)

    url_val = getattr(args, "url", None)
    if url_val:
        article = fetch_article_from_url(settings, url_val)
    else:
        if topic is None:
            topic = _resolve_topic(args, settings=settings)
        article = fetch_article_from_topic(settings, topic)
    print(f"已保存文章正文到: {article.markdown_path}")
    print(f"元数据文件: {article.metadata_path}")
    print(f"下载图片数: {len(article.image_paths)}")
    return article


def cmd_generate(args: argparse.Namespace, settings: Settings | None = None, topic: Topic | None = None):
    account_name = None
    if settings is None:
        settings = load_settings()
        if getattr(args, "account", None):
            account = resolve_toutiao_account(settings, args.account)
            account_name = account.name
            settings = get_effective_settings(settings, account)
    elif getattr(args, "account", None):
        account_name = str(args.account)

    article = None

    if getattr(args, "article_file", None):
        # ── 有 --article-file ────────────────────────────────────────────
        # 话题强制从 article.json 里的 topic 字段读取，--index 完全忽略。
        # 这保证"抓哪篇原文就围绕哪个话题写"，手动/自动两条路径统一。
        article = load_article(Path(args.article_file).resolve())
        if topic is None:
            raw = article.topic_raw  # 由 fetch_article 写入，始终存在
            topic = Topic(
                title=raw.get("title") or article.title,
                hot=str(raw.get("hot", "")),
                url=raw.get("url") or article.url,
                cover=raw.get("cover", ""),
                source=raw.get("source", "manual"),
                raw=raw,
            )
            print(f"[generate] 话题已从原文绑定信息读取：《{topic.title}》")
    else:
        # ── 没有 --article-file ──────────────────────────────────────────
        # 从 topics.json 按 index 取话题，再按 topic.title 精确匹配原文目录。
        if topic is None:
            topic = _resolve_topic(args, settings=settings)

        if topic is not None:
            try:
                from .articles import _article_dir
                matched_path = _article_dir(settings.output_dir, topic.title) / "article.json"
                if matched_path.exists():
                    article = load_article(matched_path)
                    print(f"精确匹配到话题素材: {matched_path}")
                else:
                    print(f"未找到话题 [{topic.title}] 的预抓取素材，AI 将凭话题标题独立创作。")
            except Exception as e:
                print(f"素材精确匹配异常（已跳过）: {e}")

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
    acquire_global_lock()
    settings = load_settings()
    account = resolve_toutiao_account(settings, args.account)
    effective_settings = get_effective_settings(settings, account)

    write_task_status(effective_settings.output_dir, account.name, "初始化", message="准备开始执行流水线")

    try:
        write_task_status(
            effective_settings.output_dir,
            account.name,
            "选题中",
            message="正在根据账号定位筛选热点话题",
        )
        # 1. 从池子中捞取账号匹配、未被消费、7天内最优先的单个话题
        target_tags = effective_settings.topic_keywords or [effective_settings.toutiao_category]
        db_topic = get_next_topic_for_account(
            effective_settings.toutiao_db_file,
            account.name,
            target_tags
        )
        if not db_topic:
            raise RuntimeError(
                f"在话题池数据库中未找到符合定位 {target_tags} 的未消费有效话题。"
            )
        
        db_topic_id = db_topic["id"]
        topic_obj = Topic(
            title=db_topic["title"],
            hot=str(db_topic["priority"]),
            url=db_topic["url"],
            cover=db_topic["cover"],
            source=db_topic["source"],
            raw=db_topic["raw"]
        )
        print(f"选题成功：[{topic_obj.title}]，来源: {topic_obj.source}，优先级: {db_topic['priority']}")

        if args.fetch_article:
            write_task_status(
                effective_settings.output_dir,
                account.name,
                "取材中",
                message=f"正在抓取来源详情: {topic_obj.title[:20]}",
            )
            article = cmd_fetch_article(args, settings=effective_settings, topic=topic_obj)
            args.article_file = str(article.metadata_path)

        write_task_status(
            effective_settings.output_dir,
            account.name,
            "创作中",
            message="AI 正在生成文章草稿",
        )
        draft = cmd_generate(args, settings=effective_settings, topic=topic_obj)
        args.metadata_file = str(draft.metadata_path)

        write_task_status(
            effective_settings.output_dir,
            account.name,
            "发布中",
            message="正在启动自动化环境并提交草稿",
        )
        cmd_publish(args, settings=effective_settings)

        # 消费成功，回执写入 topic_consumption
        mark_topic_as_consumed(effective_settings.toutiao_db_file, db_topic_id, account.name)
        print(f"账号 '{account.name}' 话题消费标记已登记，话题ID: {db_topic_id}")

        write_task_status(
            effective_settings.output_dir,
            account.name,
            "发布成功",
            status="success",
            message="文章已成功提交到目标账号",
        )
    except Exception as exc:
        write_task_status(
            effective_settings.output_dir,
            account.name,
            "执行失败",
            status="failed",
            message=str(exc),
        )
        raise


def cmd_run_rotating(args: argparse.Namespace) -> None:
    settings = load_settings()
    accounts = load_toutiao_accounts(settings)
    account = pick_next_account(accounts, settings.toutiao_schedule_state)
    args.account = account.name
    cmd_run(args)


def cmd_run_quota(args: argparse.Namespace) -> None:
    # 注意：这里故意不调用 acquire_global_lock()。
    # 因为 run_heartbeat() 会依次启动多个 "run --account X" 子进程，
    # 每个子进程内部会自行获取全局锁。
    # 如果在这里提前占锁，所有子进程都会因锁冲突而 sys.exit(0)，
    # 父进程却会将 returncode=0 误判为"发布成功"，导致实际上没有任何文章被发布。
    settings = load_settings()
    from .scheduler_v2 import run_heartbeat
    run_heartbeat(settings)


def cmd_run_loop(args: argparse.Namespace) -> None:
    """持续轮询：执行一轮 → 等待 interval 小时 → 再执行一轮，直到收到停止信号。"""
    settings = load_settings()
    run_loop(settings, interval_hours=getattr(args, "interval", 2.0))


def cmd_stop_loop(args: argparse.Namespace) -> None:
    """写入停止标志，轮询进程将在当前账号执行完毕后退出。"""
    settings = load_settings()
    stop_loop(settings)
    print("停止信号已写入，轮询将在当前账号完成后退出。")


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

    quota_parser = subparsers.add_parser("run-quota", help="启动智能配额查账并执行后台轮询发文")
    quota_parser.set_defaults(func=cmd_run_quota)

    loop_parser = subparsers.add_parser("run-loop", help="连续轮询：执行全部账号→等待→再执行，直到停止")
    loop_parser.add_argument("--interval", type=float, default=2.0, help="轮次间隔（小时），默认 2.0")
    loop_parser.set_defaults(func=cmd_run_loop)

    stop_loop_parser = subparsers.add_parser("stop-loop", help="发送停止信号给正在运行的轮询进程")
    stop_loop_parser.set_defaults(func=cmd_stop_loop)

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
