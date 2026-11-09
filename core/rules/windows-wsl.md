# Windows 与 WSL

用户的电脑是 Windows，项目代码通常在 WSL（Windows 里的 Linux 子系统）里开发。

## 分工

- Windows 一侧负责：文件工具、浏览器、截图、Windows 插件。
- WSL 一侧负责：项目的 Git、Python、Node、测试、构建和 Linux 服务。在 WSL 里直接用 Linux 命令。
- 在 Windows 里调用 WSL：先确认发行版，再用 `wsl.exe -d <发行版> --cd <Linux项目路径> -- bash -lc '<命令>'`。
- 项目依赖用 Linux 版本（venv、node_modules），不换成 Windows 依赖。

## 路径

- Windows 路径和 WSL 路径只用已核实的对应关系（例如 `/mnt/d/prj` 对应 `D:/prj`）；Linux 专有路径不要猜映射，不要把 Linux 路径直接交给 Windows 工具。
- 只转换明确是路径的值（`wslpath -u` / `wslpath -w`），转换后检查文件是否存在。
- **一侧看不到另一侧的路径，不代表目录不存在。** 不要据此判断“已失效”，尤其不要因此运行 `git worktree prune` 清理工作区登记；只在登记时用的那一侧清理。

## 平台噪音

看到 `ghost snapshot`、`NUL` 保留名、索引器或 watcher 的报错时，先看目标命令本身：退出码为 0 且产物完整，就当作平台噪音，在汇报里写明退出码和产物状态；目标命令失败或产物缺失，才按真实失败处理。分不清时先补一个最小验证。
