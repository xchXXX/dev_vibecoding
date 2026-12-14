---
level: regular
status: accepted
created: 2026-11-09
---
# 安装新版到本机 Codex、Claude、DeepSeek Harness

## 一句话建议
把新版守则装进你电脑上的三个助手（Codex、Claude、DeepSeek Harness），以后新开的会话默认用新版；旧版先备份再移走，随时能还原。

## 改前 / 改后
- 改前：Codex 和 DeepSeek Harness 用的还是旧版守则和旧技能；新版只在仓库里，三个助手都没用上。
- 改后：三个助手新开会话时读到的是新版守则和新版技能（bugfix、review、gto、project-ops）；Claude 额外装上门卫和验货员。

## 举个例子
你在 Codex 里新开一个会话，让它修一个 bug → 它先按新版规矩写方案、等你批准 → 你看到的是新版的方案格式，而不是旧版那套 GTO 流程。

## 施工摘要
| 项 | 内容（每格不超过两行，用平常话） |
|---|---|
| 目标 | 三个助手默认用新版 |
| 范围 | 安装器加上 DeepSeek Harness；在你电脑上装三处；装完核对 cc-switch 有没有把旧版写回 |
| 不做 | 不推送、不合并；不动 frontend-design、taste 等你自己装的技能；不碰登录凭据 |
| 做法 | 我改安装器并测试；你在 PowerShell 里粘贴一段三行命令，一次装完三处；我从这边核对结果 |
| 主要风险 | cc-switch 把旧版写回去 → 装完和你切换服务商之后各核对一次，真写回了再处理 |

## 涉及的部件
| 部件 | 它是干什么的（平常话/打比方） | 这次改它什么 |
|---|---|---|
| 安装器 | 把仓库里的守则复制到助手的配置目录，像“搬家公司” | 多认识一个目的地：DeepSeek Harness |
| DeepSeek Harness 附录 | 写给 DeepSeek Harness 看的补充说明，比如它的 Python 在哪 | 新写一份 |
| 三个助手的配置目录 | 助手每次开会话都会去读的“员工手册”所在的地方 | 装入新版，旧版先备份 |
| cc-switch | 你用来切换模型服务商的小工具，它还顺带保存并同步技能和提示词 | 不动，只核对 |

## 要同步的文档
| 文档 | 什么时候改 | 改什么 |
|---|---|---|
| `platforms/dsh/appendix.md` | 先改 | 新写 DeepSeek Harness 附录：入口和技能位置、Python 用宿主自带的 |
| `README.md` | 先改 | 安装说明里加上 DeepSeek Harness，并写明三个平台各自在哪一侧安装 |
| `docs/known-issues.md` | 实现后 | 记下 cc-switch 里存着旧版、可能写回这一点 |

## 关键前提
| 前提 | 怎么验证的 | 结果 |
|---|---|---|
| Codex 和 DeepSeek Harness 的配置在你 Windows 主目录下，现在装的是旧版 | 看了两处的入口文件开头和技能文件夹 | 成立：两处入口都是旧版标记，技能是旧版 GTO 等 |
| 我能从这边直接装 Claude | 尝试打开你电脑上 Claude 的配置目录 | 不成立：系统保护了这个目录，我碰不到。方案已改为由你在电脑上运行安装命令，三处都这样装，路径也最准 |
| cc-switch 不会把旧版写回去 | 看了 cc-switch 的设置和数据库：它存着旧版 Codex 提示词（启用中）和三个旧技能，同步方式是自动 | 未验证：它具体什么时候写回，我这边试不了。你决定不动 cc-switch，方案改为装完和切换服务商后各核对一次 |

## 为什么这样做
- 由你在电脑上跑命令：安装器会把“守则放在哪”的实际路径写进入口文件，在你电脑上运行写出来的才是 `C:/Users/Laptop/...` 这样的正确路径；我这边运行会写成我这台临时机器的路径，装了也用不了。而且 Claude 的目录我本来就碰不到。
- 放弃的办法：给安装器加“换成 Windows 路径”的功能，让我从这边直接装 Codex 和 DeepSeek Harness——Claude 仍得你装，为省两行命令多维护一套逻辑，不值得。
- cc-switch 先不动：这是你的决定。它存着旧版而且自动同步，有写回的可能，所以装完核对；真写回了再处理。

## 改造要点
### REQ-01 安装器认识 DeepSeek Harness
- 现在的问题：新版安装器只会装 Claude 和 Codex，DeepSeek Harness 装不了。
- 怎么改：安装器多一个目的地，入口文件和技能的放法和 Codex 一样，附录换成 DeepSeek Harness 自己的。
- 为什么有效：DeepSeek Harness 读的正是主目录下 `.dsh` 里的入口文件和技能文件夹（旧版就是这么装进去的）。
- 对应验收：AC-01、AC-03

### REQ-02 三个助手装上新版
- 现在的问题：新版没装到任何助手里。
- 怎么改：你在 PowerShell 里粘贴一段三行命令，一次装完三处（安装器动文件前都会先备份，所以不单独预演）；你把输出发给我，我从这边核对 Codex 和 DeepSeek Harness，Claude 由你新开会话试一下。
- 为什么有效：安装器会先备份、移走旧版技能、写入新版守则。
- 对应验收：AC-02、AC-03、AC-04、AC-06

### REQ-03 确认 cc-switch 没有铺回旧版
- 现在的问题：cc-switch 存着旧版 Codex 提示词和三个旧技能，会自动同步，可能写回。
- 怎么改：不动 cc-switch；装完后、以及你切换过服务商后，我各核对一次三处是不是还是新版。
- 为什么有效：写回了能马上发现，再决定怎么处理。
- 对应验收：AC-05

## 验收点
| 编号 | 场景 | 操作 | 期望看到 |
|---|---|---|---|
| AC-01 | 安装器装 DeepSeek Harness | 装到一个临时文件夹 | 入口文件是新版守则；旧技能被移到备份；新技能装好 |
| AC-02 | Codex 装好 | 看 Codex 配置目录 | 入口文件是新版；旧版 GTO 等技能在备份里；frontend-design、taste 原样不动 |
| AC-03 | DeepSeek Harness 装好 | 看 `.dsh` 目录 | 同 AC-02 |
| AC-04 | Claude 装好 | 你新开一个 Claude Code 会话，问它“你按哪套守则工作” | 它答得出新版守则的内容；没登记任务就改项目文件会被门卫拦下 |
| AC-05 | cc-switch 不写回 | 装完后，以及你切换过服务商后，看三处 | 仍是新版 |
| AC-06 | 能还原 | 看备份目录 | 每处都有本次安装的备份 |

## 施工流程
标准流程（常规任务）：

```mermaid
flowchart TD
    A[调查：查清原因或现状，验证关键前提] --> B[写方案：含“关键前提”“要同步的文档”]
    B --> C{你批准？}
    C -->|要改| B
    C -->|批准| D[先改定义行为的文档：接口、字段、流程]
    D --> E[照着文档写测试：先证明问题存在]
    E --> F[实现，跑测试]
    F --> G[对账：实际和文档不符先改文档；补用法文档]
    G --> H{独立审查：含文档是否一致}
    H -->|有问题：审查者给复现| I[实现者修] --> H
    H -->|通过| J{独立验收：照文档试用}
    J -->|不通过：验收者给复现| K[实现者修] --> J
    J -->|通过| L[向你汇报]
    H -.同一问题三轮未解决.-> M[停下来问你]
    J -.同一问题三轮未解决.-> M
```


本次步骤与分工：

| 步骤 | 谁做 | 交付什么 | 前置条件 / 能否并行 | 状态 |
|---|---|---|---|---|
| 改先改文档、写测试、改安装器 | 我 | DeepSeek Harness 附录、README、安装器、测试 | 你批准后 | 完成 |
| 独立审查、独立验收 | 审查者、验收者 | 结论 | 上一步完成 | 完成 |
| 在电脑上运行安装命令 | 你（我给命令） | 三处装好 | 审查和验收都通过 | 完成 |
| 核对安装结果 | 我（Codex、DeepSeek Harness）；你（Claude） | AC-02 到 AC-06 | 安装完成 | 进行中 |

## 需要你决定
- 已定：cc-switch 不动，只核对。
- 已定：Claude Code 在 Windows 上用（它跑的命令在 WSL 里执行），所以 Claude 在 Windows 的 PowerShell 里装一次就行；门卫和验货员用 Windows 的 Python 运行。
- 已定：Windows 上有 Python。
- 已定：安装由你在 PowerShell 粘贴一次完成，不单独预演。

## 详细核对区
- Codex：`C:\Users\Laptop\.codex`，入口 `AGENTS.md`（旧版标记 `ai-harness:managed-global-agents:v1`）；旧技能 command-failure-memory、fix-closure-gate、global-task-orchestrator、pre-dev-benchmark；保留 frontend-design、taste、.system。
- DeepSeek Harness：`C:\Users\Laptop\.dsh`，入口 `AGENTS.md`（旧版），技能目录 `skills/` 只扫一层；旧版适配说明见提交 db27bf2 的 `templates/platforms/dsh-appendix.md`。
- cc-switch：`skills` 表里 command-failure-memory、pre-dev-benchmark、fix-closure-gate 对 claude、codex、dsh 启用；project-ops 对 claude、codex 启用；`prompts` 表里 Codex 的旧版提示词启用中，dsh 的未启用；设置 `skillSyncMethod=auto`。
- 安装命令（Windows PowerShell，在仓库目录）：依次 `python install.py install --platform codex`、`--platform dsh`、`--platform claude`。
