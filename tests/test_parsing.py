import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "agent"))

from parsing import extract_github_url, format_deploy_result, parse_command


def test_extract_github_url_plain():
    assert extract_github_url("deploy https://github.com/mdn/beginner-html-site-styled please") == (
        "https://github.com/mdn/beginner-html-site-styled"
    )


def test_extract_github_url_bare_and_punctuation():
    assert extract_github_url("can you ship github.com/octocat/Hello-World?") == (
        "https://github.com/octocat/Hello-World"
    )
    assert extract_github_url("(https://github.com/a/b.git)") == "https://github.com/a/b"


def test_extract_github_url_none():
    assert extract_github_url("deploy my app please") is None
    assert extract_github_url("https://gitlab.com/a/b") is None


def test_parse_deploy_with_url():
    cmd = parse_command("Please deploy https://github.com/mdn/beginner-html-site-styled for me")
    assert cmd.kind == "deploy"
    assert cmd.repo_url == "https://github.com/mdn/beginner-html-site-styled"


def test_parse_deploy_without_url_asks_for_repo():
    cmd = parse_command("deploy my app")
    assert cmd.kind == "deploy"
    assert cmd.repo_url is None


def test_parse_status_logs_redeploy_demo_help():
    assert parse_command("status").kind == "status"
    assert parse_command("show me the logs").kind == "logs"
    assert parse_command("redeploy mdn-beginner-html-site-styled-abc123").kind == "redeploy"
    assert parse_command("redeploy mdn-beginner-html-site-styled-abc123").deployment_id == (
        "mdn-beginner-html-site-styled-abc123"
    )
    assert parse_command("deploy demo").kind == "demo"
    assert parse_command("help").kind == "help"
    assert parse_command("hi").kind == "help"


def test_parse_chat_fallback():
    assert parse_command("what is a Dockerfile?").kind == "chat"


def test_extract_github_url_ssh_and_subpaths():
    assert extract_github_url("deploy git@github.com:foo/bar.git") == "https://github.com/foo/bar"
    assert extract_github_url("please deploy github.com/foo/bar/tree/main") == "https://github.com/foo/bar"
    assert extract_github_url("https://github.com/foo/bar/issues/1") == "https://github.com/foo/bar"
    assert extract_github_url("https://github.com/foo/my.site") == "https://github.com/foo/my.site"
    assert extract_github_url("https://github.com/foo/my.site.git") == "https://github.com/foo/my.site"


def test_parse_stranger_first_messages():
    # Greetings with punctuation must get the deterministic help reply,
    # not depend on an LLM being up.
    for greeting in ("Hi!", "Hello!", "hey there", "你好，你能做什么？"):
        assert parse_command(greeting).kind == "help", greeting
    # A pasted SSH URL or a repo subpath is still a deploy request.
    assert parse_command("deploy git@github.com:foo/bar.git").repo_url == "https://github.com/foo/bar"
    assert parse_command("github.com/foo/bar/tree/main").kind == "deploy"
    # Chinese deploy intent without a URL asks for the repo.
    cmd = parse_command("我想部署我的网站")
    assert cmd.kind == "deploy" and cmd.repo_url is None
    assert parse_command("重新部署").kind == "redeploy"
    assert parse_command("看一下日志").kind == "logs"
    assert parse_command("部署状态怎么样").kind == "status"
    # Owner-only GitHub link asks for the full repo URL.
    cmd = parse_command("https://github.com/foo")
    assert cmd.kind == "deploy" and cmd.repo_url is None


def test_parse_unsupported_host():
    cmd = parse_command("deploy https://gitlab.com/foo/bar")
    assert cmd.kind == "unsupported_host"
    assert cmd.host == "gitlab.com"
    cmd = parse_command("deploy https://gitee.com/foo/bar")
    assert cmd.kind == "unsupported_host"
    assert cmd.host == "gitee.com"


def test_format_live_result_contains_url_and_commands():
    text = format_deploy_result(
        {
            "status": "live",
            "id": "mdn-site-abc123",
            "repo_url": "https://github.com/mdn/beginner-html-site-styled.git",
            "live_url": "https://deploy.example.com/apps/mdn-site-abc123/",
            "stack": {"kind": "static"},
            "health": {"ok": True},
        }
    )
    assert "https://deploy.example.com/apps/mdn-site-abc123/" in text
    assert "status" in text and "logs" in text and "redeploy" in text


def test_format_failed_result_is_honest():
    text = format_deploy_result(
        {
            "status": "failed",
            "id": "x-abc123",
            "repo_url": "https://github.com/a/b.git",
            "error": "npm run build failed",
            "logs": ["[t] Exit code: 1"],
        }
    )
    assert "couldn't deploy" in text
    assert "npm run build failed" in text
