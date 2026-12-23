# 软件检测与安装

解压后运行 install.cmd（Windows）或 sh install.sh（macOS、Linux）。正常交互安装会检查 Python、R 和 RStudio Desktop，缺少时提示是否安装。系统可能要求管理员批准。已有可用版本不会强制升级。仅安装 Skill 文件时不会配置 R 包。

| CMD 命令 | 用途 |
| --- | --- |
| install.cmd --check-tools | 只检查，不改动。完全没有 Python 时会先指出 Python 缺失。 |
| install.cmd --tools-only --install-missing | 只补齐三项软件，保留现有包库和定时任务。 |
| install.cmd --global --profile starter --install-missing | 补齐软件，安装入门包并注册共享库。 |
| install.cmd --global --profile starter --no-rstudio | 允许没有桌面 IDE 的机器使用 R。 |

macOS 和 Linux 请把命令中的 install.cmd 换成 sh install.sh。Windows 使用 WinGet，macOS 使用 Homebrew。Linux 使用 apt 或 dnf，若仓库没有 RStudio，请从 https://posit.co/download/rstudio-desktop/ 选择对应系统安装后重试。没有系统软件管理器时需先安装它，或从 https://www.python.org/downloads/ 、https://cran.r-project.org/ 和 Posit 官网手动安装。自定义 IDE 位置可用 RADAR_RSTUDIO 指定完整可执行文件路径。若网络或管理员策略阻止安装，请按终端提示处理。检测到 RStudio 可执行文件并不代表已测试图形界面。

## Prerequisites
Use --check-tools for a read-only inventory. Pass --tools-only --install-missing to install missing tools without changing packages or schedules. RStudio is optional with --no-rstudio. OS permissions, repository availability and package-specific system dependencies still apply. If the Linux repository lacks RStudio Desktop, use the official Posit installer for the distribution.

# Omics Package Radar · 安装与排错

此候选版本基于 RC16，包含安装和兼容性修复，发布以 GitHub 验证结果为准。

## 第一次安装

1. 解压整个 ZIP 到本机可写目录。Windows 双击 install.cmd。macOS 和 Linux 在该目录运行 sh install.sh。安装器需要 R、Python 3.9 或以上版本、可访问 CRAN 和 Bioconductor 的网络。Windows 无 Python 时可按提示选择安装。
2. 选择全局安装时，建议先选择 Starter，再按需要添加分类。只有安装 Skill 文件时不会安装 R 包。需要定时维护时保持电脑开机、联网。
3. 安装成功后，完全重启 R 或 RStudio，选择与安装器相同的 R 主、次版本。在项目以外打开 Check-R.R 并点击 Source。看到最后一行 passed 说明共享库和抽查的包可以加载。脚本本身不会加载启动文件或修改设置。

## 常见问题

- Windows 源码包需要编译时，请从 https://cran.r-project.org/bin/windows/Rtools/ 选择匹配 R 的 Rtools。部分包还需要系统库或 Java。请先配置好 64 位 JDK，JAVA_HOME 应指向包含 bin 的具体 JDK 文件夹。修复版仅在当前 R 进程内尝试修复无效路径。不会安装系统组件。
- Windows 最新二进制版可能低于源码版本。报告同时记录版本和加载状态。加载成功不保证每个分析函数都能运行。
- 如果 RStudio 选中了旧 R，请在 Tools → Global Options → General 中切换并重启。项目 .Rprofile、renv、R_PROFILE_USER 或 --vanilla 可以阻止共享库自动启用。不要在锁定的 renv 项目中强行加载。需要时使用安装器打印的绝对 activate.R 路径。
- 首次全局安装中断时，检查 reports 中的 install.csv 和 health.csv。检查进度会分批写入 tests.tsv。Windows 内存不足时，在 CMD 中先运行 set RADAR_CHECK_BATCH=20。修复依赖后，可以按报错提示调用 scripts/recover.py 验证原批次，避免从头安装。恢复操作本身不下载缺包、不配置计划任务，仅在全部检查通过后激活。若需要定时维护，随后从安装目录运行 python scripts/manage.py --global schedule 并用 python scripts/manage.py --global schedule-status 核实。
- 升级 R 主、次版本时，使用 migrate 重建匹配的库，不要复制旧版二进制包。既有项目继续使用项目自己的库。
- 如果已激活的库可用而升级失败，原库会保留。完整检查命令为 python scripts/manage.py --global check。

## English

Extract the entire archive and run install.cmd on Windows or sh install.sh on Unix. You need R, Python 3.9+, repository access and any prerequisites of the selected packages. Select a shared installation, restart R outside a project, then source Check-R.R. It verifies startup and a sample of installed packages without forcing activation. Use an appropriate JDK for Java packages and the matching Rtools for Windows source builds. Custom profiles and renv projects can override normal startup. Check reports before retrying. First-install recovery verifies an existing generation only and does not create a scheduled task.
