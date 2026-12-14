# Tasks

## 1. 规则并入 harness

- [x] 1.1 `core/CONSTITUTION.md` 加 OpenSpec 简短触发（功能/行为变更先 OpenSpec；root 为 null 先问用户；验收后归档）和按需读取入口；不超 170 行预算。
- [x] 1.2 新增 `core/rules/openspec.md`：根判断、explore/propose、批准前产物、plan 引用、tasks.md、验收后归档、豁免、维护/升级。
- [x] 1.3 更新 `README.md`/文档索引：改规则的约定里说明 OpenSpec 规则的位置。

## 2. 技能与平台

- [x] 2.1 复制 7 个 `openspec-*` 技能到 `skills/`；`openspec-workflow` 去掉 `~/.dsh` 私有路径，改为 `<HARNESS_ROOT>/rules/openspec.md` + `openspec` 命令。
- [x] 2.2 三平台 appendix 补 `--tools dsh|claude|codex` 的初始化口径。
- [x] 2.3 `~/.agents/AGENTS.md` 兼容处理：改为指向 harness 规则；保留文件不删。
- [x] 2.4 `install.py` 检查/测试补“三平台安装后 7 个 OpenSpec 技能存在”的断言；不新增安装映射。

## 3. 验证与收口

- [x] 3.1 `python -X utf8 install.py check` 通过；`python -m unittest discover -s tests` 全过；三个平台 `--target .tmp` 安装后技能/规则齐全。
- [x] 3.2 新 DSH 会话黑盒：无 OpenSpec 项目里给普通功能任务，观察是否先问初始化/走 OpenSpec；记录轨迹。
- [x] 3.3 Codex/Claude 平台 smoke：三平台静态安装已核对（入口/规则/7 技能）；Codex 运行时因本机 model 不支持 ChatGPT 账号无法验证（记限制，不算规则失败）。
- [x] 3.4 独立审查、独立验收（安装产物 + 轨迹两类证据），P2 清零后归档。
