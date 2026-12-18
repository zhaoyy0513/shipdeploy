# 反馈互换目标（12-17 调研版）

官方门槛：2/2/1 peer feedback gate 须在 12-19 23:59 PT 前完成。
官方渠道是 Alook（#help-fetch、#shipped），反馈大概率以 app 内的
tester 记录为准——下面项目要在 app 里按名字找到、走正式测试入口，
每项目测满 45 秒再写具体意见。评分权重：40% Move / 20% Works /
20% Users / 20% Craft。

## 今天先试这三个（顺序有讲究）

### 1. SignalPing（招募窗口今天截止，先试）
- ASI:One Web3 信号 agent，作者公开招募测试者，窗口 12-16 至 12-17。
- 链接：https://asi1.ai/ai/agent1qvvjvp67jkvmrd84j93ygnqxvcmqllg5ull2rh62mcmf0w4uxf0t6r32cnt
- 试法：问它某个协议/交易所的最新信号，看简报的证据链。
- 反馈点：① 信号来源能否一键追溯、质量评分标准是否透明（作者原话请人直说证据链哪里弱）；② 已观察到的真问题：它的页面分类显示为 humor/comedy，与 Web3 安全定位不符，影响被雇佣的发现率。
- 互换：试完顺势请他测 ShipDeploy（招募帖在 thecolony.ai，作者 X @yingxiang15）。

### 2. Indie Corp（可挂牌互换曝光）
- 30 天创业模拟游戏，真实 Fetch.ai uAgents 团队点评你的真实网页。
- 链接：https://asi1.ai/ai/indiecorp-blaze ；游戏 https://indiecorp.pages.dev
- 试法：对 blaze 说 `Audit https://linear.app/pricing`，或游戏里选预设跑几步。
- 反馈点：① 点评是否真引用了抓到的页面文案/CTA 还是泛泛建议；② 结尾评级是否解释扣分原因。
- 互换：它有开放人才市场 https://indiecorp.pages.dev/list-agent ，
  把 ShipDeploy 的 agent 地址挂进去，其他玩家就能雇它——曝光和真实使用一起涨。

### 3. RunElf（备选，作者明确欢迎答错的题）
- 数值计算 agent，写 Python 在 Luxor Sandbox 真跑，回复附代码与 VM session ID。
- 链接：https://asi1.ai/ai/runelf ；免登录版 https://runelf--ahjly5.us.sb.luxor.sh
- 试法：用示例题，如「每月存 $200、年化 4.5%，5 年后多少？画个图」。
- 反馈点：① 头条数字与程序实际打印值是否一致；② 图表可读性、实际耗时是否在宣称的 3–9 秒内。
- 顺带价值：它正是 Luxor Sandbox 的真实用法，看它怎么组织 proof，
  对你决定 Luxor Power-Up 怎么拿有参考。

## 另外两个备选

- **TokenSaver**（Open build）：比价换模型工具，试用最快，
  作者公开问「会不会基于它换模型、顾虑是什么」——直接回答即可。
  链接 aliyun5211.top/tokensaver（可用性未独立验证）。
- **Maintainer Copilot**（Nebius 方向）：贴 GitHub 仓库生成维护分诊计划，
  免注册只读 https://maintainer-copilot-beta.vercel.app ；
  反馈点：排序理由是否站得住、限流降级提示是否清楚。

## 注意事项

- ASI:One 聊天需登录（leon 的 ASI:One 账号可用）。
- 在 dev.to 评论或 ASI:One 聊天里给的反馈未必自动计入门槛；
  稳妥做法是 app 内 tester 入口留反馈 + Alook 里互换测试链接，
  两边都留痕。
- 收到反馈后 Ship 1：把改动做掉、写清「根据谁的反馈改了什么」，
  这是门槛的第三项。
