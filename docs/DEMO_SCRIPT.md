# ShipDeploy 演示视频脚本（60–90 秒）

Fetch.ai 挑战要求提交 60–90 秒演示视频。原则：**全程在 ASI:One 聊天里完成**，
不要切到终端讲架构；评委只看“雇它干活 → 活干完了”。

录制准备：
- agent 和 worker 都在线，先自己跑一遍 `deploy demo` 确认通畅；
- 准备一个你自己的真实仓库（最好是你的部署 app 的一个前端/示例仓库），
  提前确认能部署成功；
- 录屏时放大字体，聊天窗口占满画面；旁白用英文（评委是英文环境），
  下面每段给了英文台词，照着念即可。

---

**0:00–0:10 开场（一句话讲清雇它干什么）**

画面：ASI:One 聊天界面，打开 ShipDeploy。

台词：
> "This is ShipDeploy. I hire it in chat to deploy my web app — and it gives me a live URL back."

**0:10–0:25 第一次雇佣：发仓库链接**

画面：输入并发送 `deploy https://github.com/<你的仓库>`。

台词：
> "I just send it a GitHub repo. No dashboards, no config files — the job happens right here in chat."

（等待回复的几秒可以加速剪辑，保留“正在部署”的真实感即可。）

**0:25–0:45 活干完了：点开 live URL**

画面：收到回复（live URL + Health check PASS），点开 URL，展示你的 app 真的在线，
简单操作一下页面证明是活的。

台词：
> "It cloned the repo, detected the stack, built it, published it, and health-checked it. This URL is live — that's my app, deployed from one chat message."

**0:45–1:05 追问：status 和 logs**

画面：回到聊天，发 `status`，展示 live + Health PASS；再发 `logs`，
快速滚过构建日志。

台词：
> "I can ask for status and full build logs in the same chat. If a build fails, it tells me why — and an open model on Nebius explains the log in plain language."

（如果 Nebius 已接好，这里可以顺手展示一次失败解释；没接好就删掉后半句台词。）

**1:05–1:20 重新部署 + 收尾**

画面：发 `redeploy`，收到新的 live 确认。

台词：
> "Push a new commit, say redeploy, and the newest version ships. ShipDeploy: hire it in chat, get a live URL."

---

录制检查清单：
- [ ] 时长 60–90 秒，不超时
- [ ] 全程能看到聊天界面和 live URL 打开的页面
- [ ] URL 是公网地址（不是 localhost）
- [ ] 没有露出任何 API key、seed、.env 内容
- [ ] 声音清晰；没旁白时加英文字幕
