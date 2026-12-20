# ANI-RSS OpenList 下载器插件

从 [ani-rss-openlist](https://github.com/KKKKeybird/ani-rss-openlist) 拆出的外部下载器。基于 [ANI-RSS](https://github.com/wushuo894/ani-rss) v4.0.2 开发，沿用 GPL-2.0 许可。

## 在官方版安装

1. 从 [Releases](https://github.com/KKKKeybird/ani-rss-plugin-openlist/releases) 下载 `ani-rss-plugin-openlist.jar`，在「设置 → 插件」上传并重启。也可将 JAR 放进配置目录的 `plugins/`，同一插件只保留一份。
2. 官方 v4.0.3 及以上（含 v4.1.0）在「下载设置 → OpenList」显示专用表单。填写 OpenList 服务根地址和 Token，选择离线下载工具，并按需调整超时和重试。升级后表单中留空的参数继续沿用旧配置。官方 v4.0.2 使用通用的地址、用户名和密码栏，其中用户名填写离线工具，密码填写 Token。
3. 配置云盘保存路径和 OpenList 临时目录，测试连接并保存。新安装默认按保存路径自动识别离线工具，离线超时 60 分钟，重试 5 次。官方 v4.0.2 可在 Java 启动参数 `-jar` 之前设置 `-Dopenlist.timeout=120 -Dopenlist.retries=8`。重试填 `-1` 表示持续重试至超时。

支持动态表单的版本会预填这三个默认值。升级时，已保存的插件设置优先；官方版会在启动时回填旧配置的离线工具及已有的 JVM 超时、重试参数，再由表单补齐缺省值。

自动识别会查询任务目标目录的 OpenList 驱动，并确认对应离线工具可用。跨网盘转存时请手动选择负责离线下载的工具。支持实时选项的 ANI-RSS fork 会在展开下拉框时查询 OpenList 并列出可用工具；官方 ANI-RSS 显示 JAR 内的 OpenList 离线工具列表，自动识别同样可用。工具能否使用取决于 OpenList 版本和设置。SimpleHttp 只支持 HTTP/HTTPS，无法处理 ANI-RSS 提交的磁力链接。官方 v4.0.2 可将用户名填写为 `auto`。

使用光鸭云盘（`GuangYaPan`）需要 OpenList v4.2.5 或更高版本。先在 OpenList 后台「设置 → 其他」配置 GuangYaPan 临时目录，再把离线下载工具选为「光鸭云盘」。该临时目录必须指向光鸭云盘存储，否则 OpenList 不会启用这个离线下载工具。

普通下载按单视频种子规划，附带字幕一起归档。插件只管理 ANI-RSS 提交的任务。云端任务状态、重命名和移动计划保存在配置目录的 `cache/openlist-tasks.json`。完整校验依赖种子元数据，只有磁力链接时可能无法确认文件完整性。

## 从旧版迁移

需要独立合集、失败任务批量清理、完成通知回执或 Alist 自动迁移时，请使用 [OpenList 增强版](https://github.com/KKKKeybird/ani-rss-openlist)，该版本首次运行自动安装插件。保留整个配置目录、种子缓存和暂存目录。增强版在下载设置中单独显示 Driver、超时和重试。

官方 v4.0.2 将合集入口限定为 qBittorrent，插件会保留并跳过原有合集记录。切换到官方版前先在增强版完成合集任务，备份配置目录，使用副本并在启动前放好插件。将旧 `downloadToolType` 的 `Alist` 改为 `OpenList`，将 `provider` 的值填入 `downloadToolUsername`，超时和重试按上文设置。两个实例应分开使用配置目录。卸载插件前先切换下载器。

## 构建和验证

在 JDK 25、Python 3、curl、unzip 和 shasum 环境下运行以下命令。构建脚本校验官方 JAR 和 Lombok 的 SHA-256，编译输出仅含插件类和清单。可通过 `ANI_JAR`、`LOMBOK_JAR` 指定已下载的文件。

```sh
export ANI_JAR=/tmp/ani-rss.jar
./build.sh
python3 tests/smoke.py "$ANI_JAR" --plugin /tmp/ani-rss-plugin-openlist.jar --dynamic
```

`build.sh` 默认基于官方 v4.1.0 编译以保证不依赖主程序已移除的 OpenList 内置类；验证旧版兼容时可将 `ANI_JAR` 换为对应官方 JAR（例如 v4.0.8/v4.0.9）并运行 `tests/smoke.py ... --dynamic`。测试使用本机模拟 OpenList，验证普通下载提交、重命名、移动、任务进度和重启恢复。验证增强版时运行 `python3 tests/smoke.py /path/to/extended/ani-rss.jar`，额外覆盖首次安装、旧配置迁移、动态参数、合集及保留文件删除。原有业务回归保留在增强版仓库并针对同一发布 JAR 运行。
