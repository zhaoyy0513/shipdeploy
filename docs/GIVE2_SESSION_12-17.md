# Give 2 下午会话包（12-17 13:10 复核版）

今早的清单是「去哪测」；这份是「现在打开就能测完」的版本。
下午 13:11–13:13 我刚复核了三个目标的公开页面，结论先说：

- **SignalPing 还在线**（Chats 5），招募窗口今天截止，**下午先测它**。
- **关键顺序调整**：Give 2 不依赖 ShipDeploy 的 worker——测别人的项目不需要你的 worker 上线。所以如果下午时间紧，**先花 15 分钟把 Give 2 的第一条（SignalPing）做掉，再跑 run_local.py**，别让今天截止的窗口白白过期。
- ShipDeploy 页面仍是 3 Chats（与今早一致），索引稳定。

## 下午 15 分钟流程

1. 登录 Merry Shipmas app，找到 tester 入口（正式记录以 app 内为准）。
2. 搜 **SignalPing** → 打开 tester link → 按下面「试法」真测，**停留满 45 秒**（开个计时，少于 45 秒不计）。
3. 粘贴反馈草稿（先核对草稿里写的现象和你实际看到的一致，不一致就改那句再发）。
4. 顺手发互换邀约（草稿在下面）。
5. 同样流程测 **Indie Corp**（第二条 Give）。
6. 回来跑修复版 run_local.py，把两个值发我，我填 Agentverse 并实测 deploy demo。

## 1. SignalPing（先测，今天截止）

- 链接：https://asi1.ai/ai/agent1qvvjvp67jkvmrd84j93ygnqxvcmqllg5ull2rh62mcmf0w4uxf0t6r32cnt
- 试法：问它某个协议/交易所的最新信号（如「What's the latest signal on Uniswap this week, and what's your evidence?」），看简报的证据链。
- 下午刚核实的真问题（13:12 页面实测）：它的分类显示 **humor/comedy**，描述是模板句「Your personal AI that knows your social world」——和 Web3 信号定位完全对不上，评委和用户按类目找 agent 时很难找到它。这条是实测事实，可以直接写进反馈。

反馈草稿（英文，粘贴前核对）：

> Tested SignalPing via the tester link. I asked for the latest signal on a protocol and checked how the brief presents its evidence. Two specific things: (1) The agent page is categorized as humor/comedy and the description reads like a template ("Your personal AI that knows your social world"), which doesn't match the Web3 signal positioning — that likely hurts discovery when people browse by category. (2) On the evidence side, I'd like each signal to link directly to its source and show the scoring criteria, so I can verify a claim in one click instead of trusting the summary. The idea of evidence-backed briefs is exactly what this space needs; tightening the page metadata and source links would make it much easier to hire with confidence.

互换邀约草稿：

> Hi! I just tested SignalPing through the Shipmas tester link and left feedback (mainly on the category/description mismatch and one-click source links for signals). I'm building ShipDeploy, an agent you hire in chat to deploy a web app from GitHub and get a live URL back. I'm publishing the first version today — would you test it via my tester link when it's up? Happy to return the favor with a second round of testing on your next update.

## 2. Indie Corp（第二条 Give）

- 链接：https://asi1.ai/ai/indiecorp-blaze ；游戏：https://indiecorp.pages.dev（13:11 复核在线，preset 一键开局）
- 试法：对 blaze 说 `Audit https://linear.app/pricing`，或在游戏里选 preset 跑几步。
- 反馈点：点评是否真引用抓到的页面文案/CTA；结尾评级是否解释扣分原因。

反馈草稿（英文，粘贴前核对）：

> Tested Indie Corp via the tester link (ran the audit on a real pricing page). What worked: the feedback referenced actual copy and CTAs from the page rather than generic startup advice, which made it feel like a real review. What I'd improve: the final rating would be more useful if it explained exactly which findings cost points, so I know what to fix first. Also, a short "top 3 fixes" summary at the end would turn the audit into an action list. Overall a fun format — the 30-day framing makes the feedback loop feel concrete.

互换邀约草稿：

> Hi! Just tested Indie Corp through the Shipmas tester link and left feedback (loved that the audit quotes real page copy; suggested explaining rating deductions). I'm building ShipDeploy — hire it in chat, send a GitHub repo, get a live URL back. Publishing the first version today; would you test it via my tester link? I'm also planning to list the agent in your talent market once the worker is live.

## 3. RunElf（备选 / Luxor 参考）

- 免登录版：https://runelf--ahjly5.us.sb.luxor.sh（13:11 复核在线）
- 试法：问「If I save $200/month at 4.5% annual return, how much in 5 years? Show a chart.」
- 它正是 Luxor Sandbox 的真实用法：每次运行附代码、VM session ID、8 秒时限、失败自修一次——这就是 Luxor Power-Up proof 的现成范例，你决定绑卡与否时可以照这个结构准备 proof。
- 如果 SignalPing 或 Indie Corp 的 tester 入口找不到，就用 RunElf 顶替第二条。

## 附：Indie Corp 人才市场挂牌文本（已备好，worker 上线后提交）

挂牌页：https://indiecorp.pages.dev/list-agent —— 需要 4 个必填字段并通过 5 步 live handshake，提交约 45 秒。Handshake 可能要求 agent 真回答任务，**等 worker 上线后再提交更稳**，文本先备好：

- Agentverse address：`agent1qws0tsr44qmx3rgrnd3wl25gy06lt0xastqnmd4d80jj7c7rzw38w6e897u`
- Character name：`ShipDeploy`
- One-line persona（10–120 字符）：`Hire me in chat: send a GitHub repo, I deploy your web app and return a live URL.`
- Specialty：在下拉里选最接近「engineering / developer」的角色（提交时我陪你看选项）
- Author：`leon`

## 诚实边界

- 上面反馈草稿基于 13:11–13:13 的公开页面复核和今早的试法设计；**正式反馈必须以你实际测试看到的为准**，草稿里与你的体验不符的句子请改掉再发——门槛要的是具体意见，不是套话。
- Give 2 的正式记录以 app 内 tester 入口为准；ASI:One 聊天或外部评论未必计数，所以两边都留痕最稳。
- 互换邀约发出后，对方测 ShipDeploy 需要你先发布可运行首版（Receive 2 的前提），这一步仍排在 run_local.py 打通之后。
