# 12-18 早晨执行单（08:10 复核 + 两处修复）

## 今早复核结果（08:09–08:10 实测）

- ShipDeploy 页面 **Chats 4**，与昨晚 19:13 持平——昨夜没有新的访客撞上未上线的 worker，今天打通还来得及，不用先灭火。
- SignalPing **Chats 6**，分类仍是 humor/comedy（反馈草稿里的真问题仍成立）；Indie Corp、RunElf 页面均可达。
- 距提交截止（12-20 15:59 北京时间）约 **2 天 8 小时**；目标仍是 12-19 晚提交。

## 今早修好的两件事（已测，包已重建）

1. **Railway 内存按 0.5 GB 设计**：今早复核 Railway 官方支持答复，Trial 的 1 GB 是所有 replica 合计，**单 replica 封顶 0.5 GB**，比昨晚手册假设的紧。worker Dockerfile 已收紧：Node heap 上限 320 MB、最多 2 个常驻 server、构建串行。今早冒烟实测：worker 常驻约 **52 MB**，mdn 示例站真实部署 live、健康检查 PASS，静态主路径在 0.5 GB 内很宽裕。
2. **Node 升到 22**：今早拿 heroku/node-js-getting-started 试 Node 部署时发现它已要求 Node 22+，而 worker 还装 Node 20。Dockerfile 与生成的部署 Dockerfile 已统一改 Node 22，避免评委拿现代仓库来时因版本被拒。
   - 诚实边界：Node 的 npm 构建今早在我的沙箱仍因网络代理失败（npm 内部错误，非代码问题），所以 Node 路径的最终验证仍在上线后的出站实测那一步；静态路径已完整证明。36/36 测试通过。

## Railway 顺序改了一步：先验证，再部署

昨晚手册是「部署完再测出站」。今早复核发现可先到 **railway.com/verify** 看 Full/Limited：

- **Full Trial** → 按手册部署 Railway（Root Directory 填 `worker`，加 `WORKER_API_KEY`，生成域名），然后出站实测 mdn 示例。
- **Limited 且验证过不去** → **跳过 Railway 直接 Render**（`render.yaml` 已备）：Render 免费版出站只拦 SMTP 端口，HTTPS 克隆和 npm 不受限，代价是 15 分钟休眠、唤醒约 1 分钟，agent 已有唤醒逻辑。
- git push 若卡住超过 10 分钟：备选是 Railway CLI 在 `worker/` 目录 `railway up` 直接部署本地代码，先让 worker 上线，GitHub 推送随后补（提交时仍建议有公开仓库）。

## 今天的两个时间窗

1. **15:59 前测 SignalPing（Give 2 第一条）**：它的招募写 Wed/Thu (Dec 16-17)，按太平洋时间 Dec 17 23:59 = 北京时间**今天 15:59**。今早测仍在作者招募窗内，互换回测概率最高；15 分钟流程和草稿在 `GIVE2_SESSION_12-17.md`，草稿须以你的实际测试为准。过 15:59 后测仍计入 app 内 tester 门槛，只是互换概率低一些。
2. **今天发布可运行首版**：Receive 2 的时钟从发布那刻开始。发布拖到 12-19，就只剩约 1 天给 2 名同伴测试再发 Ship 1，风险明显变大。今天发布，12-19 白天盯反馈、发 Ship 1，晚上提交，节奏最稳。

## 今天的顺序（约 55 分钟，Muse 陪跑）

1. 推 GitHub 公开仓库（解压新版 shipdeploy.zip，三条 git 命令），把仓库 URL 发 Muse 核对。
2. Railway 登录 → verify 看 Full/Limited → 按上面分支部署 worker → 出站实测 mdn 示例拿到 live URL。
3. Muse 把 worker 域名和 key 填进 Agentverse（换 12-17 晚的 hosted_agent.py），重启后 ASI:One 实测三连：`Hi!` → `deploy demo` → `status`。
4. 登录 Merry Shipmas app 发布首版，把互换邀约发给 SignalPing 和 Indie Corp。
5. 测 SignalPing（15:59 前）拿 Give 2 第一条，顺势互换；再测 Indie Corp 拿第二条。
6. worker 通了之后发外部邀约攒评分证据（文案在 `SUBMISSION_PACK_12-16.md`）。
7. 今晚走一遍提交表草稿，12-19 晚正式提交。

## 还没定的事（不挡今天）

- Luxor 绑卡拿 Power-Up proof：12-19 前决定即可，Railway/Render 路线不影响。
- Google Cloud 长期服务器：与 ShipDeploy 分开，等你选付款方向后再动，今天不碰。
