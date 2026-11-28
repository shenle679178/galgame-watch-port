# 免费中转站打工方案（RELAY_PLAN）

> 目标：用免费/近零成本的模型算力，把 20 部 9P/10P 宽屏 galgame 的迁移做完，
> 我这边只做「发模板 → 校验 → 打回重写 → 验收 → 打 APK」，把成品文件交给用户。

## 一、先把分工说清楚（这决定了免费站到底能省多少钱）

| 环节 | 谁做 | 花钱吗 |
|---|---|---|
| RPK 解包、脚本解析、图片抽取、立绘差分回退 | 本机 Python | 0 |
| 剧本块统计（主导角色、CG 前缀、选项定位） | 本机 Python（规则算法） | 0 |
| `routes.json` 初稿生成 | 本机 Python（规则算法） | 0 |
| 边界模糊处的语义判断（"这一段算共通线还是角色线"） | 免费中转站模型 | 0（或极低） |
| 未知脚本格式的逆向猜测（读样本 → 推字段含义） | 免费中转站模型 | 0 |
| 校验、打回、重跑、交叉投票 | 本机脚本 `relay_client.py` | 0 |
| Kotlin/Compose 改代码、Gradle 构建、装表、截图验收 | 本机 + 我这个会话 | 低 |
| 最终 APK / 资源包 / 文档 | 本机 | 0 |

**关键事实：免费中转站不能操作电脑。** 它只能产出文本（JSON、Python 片段、判断结论）。
解包、构建、装机这些"手"永远在本机跑。所以它省的是**判断类文本活**，不是全部工时。

好消息是：这个项目里 80% 的活本来就是确定性的，用本地规则算法就能做完，
根本不需要模型。免费站只补最后那 20% 的歧义裁决。

## 二、已落地的基础设施（本机，零成本）

| 文件 | 作用 |
|---|---|
| `_tools/relay_client.py` | 多站轮换 + 令牌桶限速 + 指数退避 + 严格 JSON 抽取 + **校验不过自动打回重写（最多 3 轮）** + 用量记账 `relay_usage.jsonl` |
| `_tools/route_schema.py` | `routes.json` 契约校验器：字段齐全、页段不重叠、nodeIds 存在且不重复认领、character/CG 前缀必须在真实资源表里、覆盖率不能漏块 |
| `_tools/tasks/routes_system.md` | 发给免费模型的模板 A：剧本块 → 路线归属，含硬规则和判定方法 |
| `_tools/relay_sites.json` | 站点清单（base_url / key / rpm / 模型偏好） |

`relay_client.py` 的 `ask_json()` 就是"监督"本体：
模型输出 → 抽 JSON → 本地 validator 校验 → 有错就把错误原文回灌 → 最多 3 轮 → 仍不过就标记失败交给我。

## 三、2026-11-08 23:30 实测结果

| 站点 | 类型 | 从本机可达 | /v1/models | chat |
|---|---|---|---|---|
| `openrouter.ai` | 官方免费层 | ✅ | ✅ 461 个模型 | 需 key（401） |
| `api.llm7.io` | 无需注册的公共网关 | ✅ | ✅ 68 个模型 | 需真 key（401） |
| `kapibala.asia` | 国内公益站 | ❌ 不可达 | 0 | - |
| `freeapi.site`（露娜） | 国内公益站 | ❌ 不可达 | 0 | - |
| `qingjiu.nemodesk.top` | 国内公益站 | ❌ 不可达 | 0 | - |
| `88888.qzz.io` | 国内公益站 | ❌ 不可达 | 0 | - |

结论：**国内公益站从这台机器连不上**（域名解析/线路问题），
`openrouter` 与 `llm7` 通但都要 key。所以现在缺的不是方案，是 **1–2 个 key**。

## 四、推荐的免费算力来源（按"国内能不能直连"排序）

| 来源 | 免费额度 | 注册门槛 | 国内直连 |
|---|---|---|---|
| SiliconFlow 硅基流动 | 实名后多模型免费 | 手机号 + 实名 | ✅ 快 |
| ModelScope 魔搭（阿里） | 2000 请求/天 | 手机号 | ✅ 快 |
| 智谱 GLM Flash | 免费 | 手机号 | ✅ 快 |
| OpenRouter | 18 个 $0 模型 | 邮箱/GitHub | ⚠️ 需网络条件 |
| Cloudflare Workers AI | 10000 neurons/天 | 邮箱 | ⚠️ |
| Google AI Studio | 1500 请求/天 | 邮箱 | ⚠️ |
| Groq | 1000 请求/天 | 邮箱 | ⚠️ |

对一个"读剧本块统计、输出 JSON"的任务，GLM Flash / Qwen Flash / DeepSeek Flash 这一档完全够用，
不需要 Opus/Sonnet 级别。也就是说**免费额度足够跑完 20 部**。

## 五、流水线（每部游戏固定 7 步，全部可断点续跑）

```
1  unpack     RPK → 脚本 + 图片 + 配置          本机 Python
2  audit      页数/立绘/CG/背景完整性           本机 Python
3  stat       每块主导角色、CG 前缀、选项位置    本机 Python
4  routes     规则生成 routes.json 初稿          本机 Python
5  judge      歧义块交给中转站模型裁决           中转站 + 校验器
6  build      pack → assets → APK               本机 Gradle
7  verify     装机、进游戏、截图、点选项          本机 adb
```
第 4 步能覆盖大部分作品；只有第 5 步吃 token。

## 六、成本估算

| 方案 | 20 部总成本 |
|---|---|
| 全靠本会话（DeepSeek 官方 15 元余额） | 够，但长上下文反复发送会吃掉大半 |
| 本机规则算法 + 免费站裁决（本方案） | **接近 0**，本会话只做编排，5–10 元量级 |
| 全靠付费强模型 | 100–400 元 |

## 七、需要用户做的一件事

给 1–2 个 key（任意一个即可开工）：

- **硅基流动**：`https://cloud.siliconflow.cn` → 手机号注册 → 实名 → API Keys 新建，形如 `sk-xxx`
- **OpenRouter**：`https://openrouter.ai/keys` → 新建 key，形如 `sk-or-v1-xxx`
- 或者把已有公益站账号的 key 发来（哪怕只剩几百额度）

拿到 key 后我会：
1. 填进 `_tools/relay_sites.json`
2. 跑 `python _tools/relay_client.py --probe` 确认可用模型
3. 拿千恋万花当基准，把规则版 `routes.json` 和模型裁决版对比，确认监督层真的能拦住错答案
4. 然后按 20 部批量跑，每部产出 APK 交给用户装表
