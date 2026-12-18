# ShipDeploy 12 月 15 日上线说明（上午复核版）

今早在你确认剩余步骤计划之后，我把今天的关键路径又验了一遍：查了官方
挑战指南的最新版、复核了 Luxor 和 Nebius 两条 credits 线，并对 agent 做
了一次「评委陌生人第一句话」审计。下面是结论和已完成的修改，你今天
照计划走即可，不用再做判断。

## 一、今天真正的关键路径变了：agent 注册不能滑

官方 Fetch.ai 指南写明：**Agentverse 到 ASI:One 的搜索索引需要 8–24
小时**，且 seed 一旦定下整周不能换（换 seed = 换地址 = 索引作废）。

所以今天的顺序建议微调为：

1. 建 Merry Shipmas 项目锁定 Fetch.ai Main（5 分钟，你确认我执行）
2. 推 GitHub 公开仓库（15 分钟，包已备好，见第三节）
3. 本地跑通 deploy demo（20 分钟）
4. **立刻启动 agent 连 mailbox 完成注册**（让索引时钟今天就开始走）
5. Luxor worker 上线 + 公开 URL（与第 4 步可并行准备）

评委的 30 秒检查是：打开 `https://asi1.ai/ai/<handle>` → 发一句示例
prompt → 20 秒内看到具体结果。提交必需 proof 里就有这个直达链接和
一句示例 prompt（已定：`deploy https://github.com/mdn/beginner-html-site-styled`）。

## 二、陌生人第一句话审计：修了 5 类死角

评委是陌生人，第一句话说什么都有可能。今早我测了 41 种第一句话，
发现并修好了这些原来会卡住或答错的情况（mailbox 版和 Hosted 版同步
修改，并写成了自动测试）：

- `Hi!` / `Hello!` / `hey there`（带标点的问候）→ 现在直接给自我介绍，
  不再依赖大模型在不在线
- `git@github.com:foo/bar.git`（SSH 链接）→ 现在能识别并部署，之前会
  误答「请给我仓库链接」
- `github.com/foo/bar/tree/main`（带子路径的链接）→ 现在能提取仓库
- `我想部署我的网站`（中文无链接）→ 现在会引导发仓库链接；中文的
  重新部署/日志/状态也都能识别
- GitLab / Gitee 等非 GitHub 链接 → 现在明确说明只支持 GitHub 公开
  仓库，并给出镜像到 GitHub 或先试 demo 的替代做法

另外按官方的响应时限要求补了三件事：部署开始后几秒内先回一条
「部署中」进度消息（构建慢也不会显得卡死）、大模型回答加了 12 秒
超时兜底、成功时 live URL 先发。

测试结果：**34/34 通过**（原来 28 个，新增 6 个覆盖上面这些情况）。

## 三、GitHub 推送包已备好，可直接推

- 新的 `shipdeploy.zip` 已按公开仓库的标准整理：26 个文件，内部计划、
  作战表、邮件草稿都不在包里
- 已做密钥扫描：没有 .env、没有 API key、没有 seed；`.gitignore` 已排除
  `.env` 和缓存目录
- 已在干净目录里模拟 `git init && git add -A` 并跑通全部 34 个测试

你推的时候只需要：

```bash
unzip shipdeploy.zip && cd shipdeploy
git init && git add -A && git commit -m "ShipDeploy: ASI:One deployment agent"
# 在 GitHub 新建公开仓库 shipdeploy 后：
git remote add origin https://github.com/<你的用户名>/shipdeploy.git
git push -u origin main
```

## 四、Credits 两条线复核结果（与昨天不同）

- **Luxor $250：活动已结束。** 今天打开 Luxor 活动页显示 offer ended，
  活动 credits 不再发放。好消息是新账号标准政策仍有 $100 免费 credits、
  免费建 workspace，worker 上 Luxor 的路还通；注册流程若卡住，备选是
  本机跑 worker + Cloudflare Tunnel，评审周保持开机。
- **Nebius $75：不存在预付 voucher。** 官方指南写明没有 upfront
  voucher，比赛周 token 用量自付，$75 链接 404 与此一致，不用再等它
  修复。Nebius Power-Up 的评审证据是：公开仓库里有真实 Token Factory
  调用、聊天里有实时 badge（真实模型 + 延迟 ms + tokens/sec）、后台有
  真实 token 用量。代码今早已按这个标准改好：每次部署都会附一条
  Nebius 摘要 + 真实测量的 badge（成功时 live URL 先发、摘要随后）。
  你只需要决定是否愿意自付少量 token 用量（摘要很短，用量极小）并
  注册 Token Factory 拿 key；不接 Nebius 也不影响 Fetch.ai Main 提交。
- **OpenAI $100**：官方指南再次确认仅限 SF 现场签到，线上替代方式的
  邮件草稿仍在等你确认发送。

## 五、今天需要你拍板的还是那一步

计划的第一步没有变：确认建项目锁定 Main。建好后我接着带你推 GitHub
（包已备好）、跑本地 demo、启动 agent 注册让索引时钟走起来。

两个小决定可以顺手一起定：
- Nebius Power-Up：接（自付少量 token）还是先不接（只做 Main + Luxor）
- OpenAI credits 邮件：现在发还是等提交后
