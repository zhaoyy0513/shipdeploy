# ShipDeploy worker 上 Google Cloud：用迎新赠金开云服务器

背景：leon 的 Google Cloud 账号有「迎新赠金」可用（2026-12-15 截图显示剩余
$2,351.17、100%。该金额与 Google 新用户 $300 赠金按港币结算的换算一致
（$300 × 7.83 ≈ HK$2,349），实际币种与到期日以控制台 Billing → Credits
为准，创建前需核对）。赠金有效期通常为开通后 90 天。

## 为什么选 us-central1（爱荷华）

- us-west1（俄勒冈）、us-central1（爱荷华）、us-east1（南卡罗来纳）是
  Google Cloud Always Free 免费层唯一覆盖的三个区：每月 1 台 e2-micro
  （2 共享 vCPU / 1 GB）+ 30 GB 标准盘免费，赠金过期后也能继续用。
- 三个区同属 Google 最低价档；us-central1 在美国中部，对美国/欧洲评委的
  延迟均衡，容量最充足。leon 从中国 SSH 时俄勒冈略快，差距约几十毫秒，
  对部署任务无影响。

## 两阶段配置（关键：先用赠金保比赛，再降到长期免费）

ShipDeploy worker 要克隆仓库、跑 `npm install` + 构建、还要用 Docker 跑
用户应用。e2-micro 只有 1 GB 内存，构建 Node 应用很容易内存不足或超时，
评委 20 秒检查会吃亏。所以：

### 阶段 1（比赛 + 评审期，用赠金）

| 项 | 配置 |
|---|---|
| 名称 | `shipdeploy-worker` |
| 区域/可用区 | us-central1 / us-central1-a |
| 机型 | **e2-standard-2**（2 vCPU / 8 GB） |
| 系统 | Ubuntu 24.04 LTS |
| 磁盘 | 30 GB Balanced 持久盘 |
| 网络 | 预留静态外部 IPv4；允许 HTTP/HTTPS；网络层级 Standard |
| 月成本（us-central1 标价） | 计算 $48.91 + 盘 $3.00 + IPv4 $3.65 ≈ **$55.56/月** |

$300 赠金按此配置可用约 5 个月，但赠金 90 天到期，实际 3 个月约花 $167，
绰绰有余。出口流量另计（Standard 层每月前 200 GiB 免费），评审流量很小。

备选省钱档：e2-medium（2 共享 vCPU / 4 GB）约 $31.11/月，构建慢一些，
但仍可完成部署；e2-micro 不建议在比赛期用。

### 阶段 2（赠金到期后，长期近免费）

停机 → 更改机型为 **e2-micro** → 开机（同区同盘，几分钟完成）：

- 计算 + 30 GB 标准盘在 Always Free 额度内，$0；
- 唯一固定成本是外部 IPv4 约 $3.65/月；若改用 Cloudflare Tunnel 出站
  连接（不需要外部 IPv4），可降到 $0，但隧道地址稳定性不如静态 IP；
- 4 GB 以上构建需求出现时可随时再升回 e2-medium（约 $31/月）。

注意：免费层只覆盖**标准**持久盘。阶段 1 用 Balanced 盘换构建速度，
每月多 $3；阶段 2 想完全免费需把盘换成标准盘（快照 → 新建标准盘 →
挂载），或保留 Balanced 盘每月付 $3。

## 成本防护（开机器时一并做）

1. **预算提醒**：Billing → Budgets & alerts 建一个 $20 预算，50%/90%/100%
   三档邮件提醒。预算提醒只提醒、不自动停机。
2. **确认账号类型**：Free Trial 账号在赠金用完/90 天后自动停机，不会
   自动扣卡；已升级 Paid 的账号赠金用完后会正常扣卡——以控制台显示为准。
3. 只开这一台机器；不用时在控制台点「停止」即可停计算费（盘和静态 IP
   仍有少量费用，静态 IP 未绑定时更贵，长期不用就释放 IP）。

## 创建步骤

1. Compute Engine → 创建实例，按上表填；展开「高级选项 → 管理 →
   启动脚本」，粘贴 `deploy/gcp-startup.sh` 全部内容（开机自动装
   git / Node 20 / Docker / Caddy / Python 环境）。
2. 创建后在「VPC 网络 → IP 地址」把该实例的外部 IP 预留为静态
   （避免重启换 IP 导致 worker 地址失效）。
3. SSH 进机器（控制台「SSH」按钮即可），上传 `shipdeploy.zip`，
   运行 `bash gcp-finish-setup.sh`（脚本在 zip 的 `deploy/` 里）。
   脚本会：解压代码、装依赖、生成 WORKER_API_KEY、用
   `<IP>.sslip.io` 免费域名 + Caddy 自动开 HTTPS、注册 systemd 常驻、
   自检 `/health`。
4. 把脚本输出的 `PUBLIC_BASE_URL` 和 `WORKER_API_KEY` 填回 Agentverse
   的 ShipDeploy agent（`DEPLOY_WORKER_URL` / `WORKER_API_KEY`），重启
   agent，在 ASI:One 里发 `deploy demo` 端到端验证。

## 与 Luxor Power-Up 的关系（重要取舍）

ShipDeploy 项目已锁定 Luxor 为 Power-Up，其 proof 要求 Luxor 云 URL 和
agent 在 Luxor 上真实运行。用 Google Cloud 跑 worker 能最快让 Fetch.ai
Main 跑通（Main 不要求 Luxor），但 Luxor Power-Up 的 $2,500+ 奖金需要
另在 Luxor 上部署一份并提交 Luxor URL 才能拿到。建议顺序：先 GCP 上线
保 Main 提交；时间允许且 leon 同意绑卡后，再补 Luxor 部署拿 Power-Up。

## 自检清单

- [ ] 控制台核对赠金币种、剩余金额、到期日、账号类型（Trial/Paid）
- [ ] 预算提醒已建（$20，三档）
- [ ] VM 创建成功，静态 IP 已预留
- [ ] `https://<IP>.sslip.io/health` 外网可达且证书正常
- [ ] worker 常驻（重启 VM 后自动起来）
- [ ] Agentverse 已填 DEPLOY_WORKER_URL + WORKER_API_KEY 并重启
- [ ] ASI:One 里 `deploy demo` 拿到 live URL 并能打开
