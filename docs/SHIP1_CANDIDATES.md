# Ship 1 候选补丁（收到反馈后对号入座，5 分钟发出）

Ship 1 的门槛是「按收到的反馈发一个更新」。下面三个补丁都已想好改法，收到哪类反馈就发哪个，并把更新说明写成「Based on tester feedback: …」。不要在收到反馈前先发——顺序反了就不算反馈驱动的更新。

## 候选 A：部署失败时给一句可执行的修复提示（对应「失败了不知道怎么办」类反馈）

改 `agent/hosted_agent.py` 的 `_format_result` failed 分支，按 error 关键词追加一句提示：

- error 含 `Could not clone` → "Tip: make sure the repo is public and the URL points at the repo root."
- error 含 `npm install failed` / `npm run build failed` → "Tip: run the same command locally; the log tail above shows the first failing line."
- error 含 `no index.html` → "Tip: add an index.html at the repo root or a build script that outputs dist/index.html."
- error 含 `could not detect` → "Tip: supported shapes are a static index.html, package.json with build/start, requirements.txt, or a Dockerfile."

更新说明模板：`Ship 1: failed deploys now end with a concrete fix tip matched to the error, based on tester feedback that failures were hard to act on.`

## 候选 B：status 回复带上耗时和直达链接（对应「不知道还要等多久 / 链接不好找」类反馈）

改 `_format_result` 与 status 分支：live 时第一行就是 live_url，status 时附 `Started: <created_at>` 与当前阶段（cloning/building 的中文进度词）。worker 返回的 deployment 已含 created_at/updated_at，无需改 worker。

更新说明模板：`Ship 1: status replies now show the live URL first and how long the deploy has been running, based on tester feedback.`

## 候选 C：首次问候直接给可复制的示例（对应「不知道怎么开始」类反馈）

改 `_help()`：第一行后直接给两条可复制命令——`deploy demo` 和 `deploy https://github.com/mdn/beginner-html-site-styled`，并注明「public repos only」。

更新说明模板：`Ship 1: the greeting now leads with two copy-paste commands (deploy demo / deploy a repo), based on tester feedback that the first step wasn't obvious.`

## 发出流程（任一候选）

1. 改 hosted_agent.py 对应函数，本地跑 `python -m py_compile agent/hosted_agent.py`。
2. 粘贴到 Agentverse Build tab，重启 agent，ASI:One 实测一遍相关路径。
3. 在 Merry Shipmas app 的更新里写更新说明（引用反馈原话一句 + 改了什么）。
4. 截图留痕：反馈原文 + 更新说明 + 实测结果，放进提交证据。
