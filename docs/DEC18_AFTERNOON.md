# 12-18 下午执行单（13:13 复核，顺序改了）

## 下午复核结果（13:11–13:13 实测）

- ShipDeploy 页面 **Chats 4**，与今早 08:09 持平——上午没有新访客，也还没有迹象显示 worker 已被接通实测。
- SignalPing **Chats 6**，分类仍是 humor/comedy（反馈草稿里的真问题仍成立）；Indie Corp 的 blaze 页面可达；RunElf 免登录版在线。
- SignalPing 招募窗按太平洋时间 Dec 17 23:59 = 北京时间**今天 15:59** 关闭，从 13:13 算还剩 **2 小时 46 分钟**。
- 距提交截止（12-20 15:59 北京时间）约 **2 天 2 小时 46 分钟**；目标仍是 12-19 晚提交。
- 仪表盘的 Feedback 计数我没能核实：打开项目页被邮箱验证码登录挡住（页面只显示 "Sign in / Send code"），我没有发送验证码。你登录 app 时顺手看一眼 Give/Receive/Ship 三个计数，或者截图发我，我据此调整后面的顺序。

## 顺序改动：Give 2 两条先做，再上 Railway

今早的顺序是 Railway 先行、Give 2 排在第 4–5 步。上午已经过去、worker 还没动静，这个顺序的风险变了：Railway 只要卡一次（verify 是 Limited、git push 慢），15:59 的招募窗就会在排障中过期。Give 2 不依赖 worker，所以下午改成：

### 第一段：Give 2 两条（约 25 分钟，先做）

1. 登录 Merry Shipmas app（邮箱验证码在你自己浏览器里收），先看一眼 Feedback 计数。
2. 搜 **SignalPing** → tester link 真测，开计时**停留满 45 秒**：问它某个协议的最新信号和证据。反馈草稿在 `GIVE2_SESSION_12-17.md`，粘贴前核对与你实际看到的一致，不一致就改那句。
3. 同样流程测 **Indie Corp**（对 blaze 说 `Audit https://linear.app/pricing`），拿 Give 2 第二条。tester 入口找不到就用 RunElf 顶替。
4. 互换邀约先别发——等首版发布后发，邀约里"publishing today"才落到实处。

过 15:59 测仍计入 app 内 tester 门槛，只是作者互换回测概率低一些。所以哪怕你 16:00 才看到这条，第一段照做不误。

### 第二段：Railway 上线 worker + 发布首版（约 40 分钟）

1. 推 GitHub 公开仓库（新版 shipdeploy.zip 三条命令），仓库 URL 发我核对。
2. railway.com/verify 先看 Full/Limited：Full 按 `RAILWAY_DEPLOY.md` 部署（Root Directory 填 `worker`，加 `WORKER_API_KEY`，生成域名）；Limited 跳过 Railway 直接 Render。
3. 出站实测 mdn 示例拿到 live URL → 我把域名和 key 填进 Agentverse 重启 → ASI:One 实测 `Hi!` → `deploy demo` → `status`。
4. 登录 app 发布可运行首版（Receive 2 的时钟从这一刻开始），然后把互换邀约发给 SignalPing 和 Indie Corp。

### 今晚

- 走一遍提交表草稿（预填答案在 `SUBMISSION_PACK_12-16.md`），12-19 晚正式提交。
- Luxor 绑卡拿 Power-Up proof 的决定 12-19 前做即可，Railway/Render 路线不影响。
- Google Cloud 长期服务器与 ShipDeploy 分开，今天不碰。

## 如果今天只剩 20 分钟

只做第一段的 SignalPing 一条（15 分钟）：Give 2 第一条落袋、招募窗内互换概率最高，其余全部顺延到今晚或明早，截止还有 2 天，不会因此出局。
