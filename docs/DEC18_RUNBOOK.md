# 12-18 冲刺手册（12-17 晚备好，明早照着走）

今晚 19:13 的新情况：ShipDeploy 在 ASI:One 显示 **Chats 4**（今早 3、昨天 2），SignalPing Chats 6 且招募帖写的是「Wed/Thu (Dec 16-17)」、没写时区。也就是说已经有人来试 ShipDeploy 了，而 worker 还没上线——明早第一优先级就是把 worker 打通，让下一次真实访问拿到 live URL。

## 今晚可选（15 分钟，不做也不耽误明早）

- 测一次 SignalPing 拿下 Give 2 第一条：招募窗口按太平洋时间算明早还开、按北京时间今晚就关，今晚测最稳。流程和草稿在 `GIVE2_SESSION_12-17.md`。注意：Give 2 的门槛认 app 内 tester 记录，不认作者的招募窗口，所以明早测也计数；今晚测的额外好处是作者正在招人，互换回测的概率更高。
- 推 GitHub 公开仓库（3 条命令，`SUBMISSION_PACK_12-16.md` 里有），明早 Railway 部署就能直接选仓库。

## 明早核心冲刺（约 40 分钟，Muse 陪跑，你只做登录批准和点确认）

1. **推 GitHub**（若今晚没推）：解压今晚更新的 shipdeploy.zip，`git init && git add -A && git commit && git push`，把仓库 URL 发 Muse 核对（公开、无密钥）。
2. **Railway 上线 worker**（约 15 分钟）：按 `RAILWAY_DEPLOY.md` 走——GitHub 登录 Railway、从仓库部署、Root Directory 填 `worker`、加 `WORKER_API_KEY`、生成域名。免绑卡，试用期不休眠，你的电脑不用开着。
3. **出站实测**（2 分钟，决定去留）：curl 部署 mdn 示例仓库。`live` 且页面能打开 → 继续；clone 与 zip 兜底都失败 → 切 Render（`render.yaml` 已备，约 10 分钟）；再不行 → 本地 `run_local.py` 隧道兜底。
4. **接通 agent**（约 10 分钟）：Muse 把 Railway 域名和 key 填进 Agentverse 的 ShipDeploy（换今晚更新的 hosted_agent.py：进度先行、冷启动自动唤醒重试），重启后在 ASI:One 实测三连：`Hi!` → `deploy demo` 拿到 live URL → `status`。这一步过了，ShipDeploy 才算真能被评委雇佣。
5. **发布首版**（5 分钟）：登录 Merry Shipmas app 发布可运行首版，Receive 2 的时钟从这一刻开始；顺手把互换邀约发给 SignalPing 和 Indie Corp（草稿在 `GIVE2_SESSION_12-17.md`）。
6. **Give 2 第二条**：测 Indie Corp（草稿已备），RunElf 备选。
7. **发外部邀约攒评分证据**：worker 通了再发（文案在 `SUBMISSION_PACK_12-16.md`，带正式链接）。顺序别反——现在发，对方只会看到 worker 无响应。

## 明天下午到 12-19

- 盯 Receive 2：至少 2 名同伴测过后，按真实反馈从 `SHIP1_CANDIDATES.md` 选对应补丁，5 分钟发 Ship 1 更新并写更新说明。
- Luxor 决定（12-19 前）：绑卡拿 $400 Power-Up 的 proof，还是放弃只拼 Fetch.ai Main。Railway 路线不影响这个决定；RunElf 的 Luxor proof 结构可照抄。
- 12-18 晚走一遍提交表（预填答案在 `SUBMISSION_PACK_12-16.md`），12-19 晚正式提交，留 12-20 上午做缓冲。截止 12-20 15:59 北京时间。
- 提交后到评审结束：worker 保持在线（Railway 试用期不休眠；keepalive workflow 已备，仓库变量 `WORKER_URL` 设好即可）。

## 如果明早时间很少

最小可行版（20 分钟）：推 GitHub → Railway 部署 → 出站实测 → 接通 agent 实测 deploy demo → 发布首版。Give 2 和邀约可以下午补；但首版发布越早，Receive 2 和 Ship 1 的时间越宽裕。
