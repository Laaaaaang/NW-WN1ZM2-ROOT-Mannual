# 哪些内容没有放进公开仓库

原则：**公开方法与原创检查代码，不公开 Sony/第三方的表达性内容、设备秘密和可直接滥用
的完整利用件。** 下表说明排除项和原因；仓库中没有任何指向私人主机绝对路径的实际链接。

| 类别 | 例子（仅本地/未提交） | 不上传原因 |
|---|---|---|
| 设备密钥材料 | 48 字节 updater key/IV、KeyProbe 日志中的 hex、任何硬编码在脚本里的 key | 设备敏感凭据/潜在保密信息；公开没有正当必要性 |
| Sony 固件及派生物 | `.upg`、解密后的 OTA `.zip`、`payload.bin`、提取出的分区 `.img` | 第三方受版权保护内容；免费可下载不等于可再分发 |
| boot 镜像 | 原厂 `boot.img`、Magisk 修补后的 boot、`vendor_boot`/`dtbo`/`vbmeta` dump | 含 Sony 内核/ramdisk 等代码，且是针对该机的修改镜像 |
| 专有程序/反编译内容 | Sony updater APK（`automagic.apk`）、反编译 Java/Smali/resources、私有库 | 版权/许可限制；反编译分析不赋予再分发权 |
| Sony vendor_boot 里的模块 | `ramdisk.cpio`、`lib/modules/*.ko`、解包目录 | 不是 root 必需；部分为专有、部分声明 GPL 但需源码合规；本仓库只给元数据/功能说明 |
| 完整利用工具 | 我们的 `KeyProbe.java`/DEX/签名 APK、Zygote 注入 shell/payload、设置篡改脚本、keystore | 双用途提权/绕过链；不提供可直接复制的凭据窃取工具 |
| 通用固件解密器 | 解码 UPG 并输出解密 ZIP 的脚本 | 可能被视为规避技术措施的工具；文档仅描述格式和原理 |
| 设备/主机私有数据 | 序列号、ADB 设备列表、截图、UI dump、SELinux 策略 dump、完整包列表/分区哈希日志、本机绝对路径、私人备份目录名 | 隐私/不必要的设备指纹/本地环境信息 |
| 其他第三方二进制 | Sony/Adobe/Google 等工具、样本固件、Sony GPL 参考源码完整拷贝 | 由各自许可证约束；NOTICE 只链接官方上游 |

## 对“关键缺失模块”的说明

我们实际 root **没有依赖任何额外自编或缺失内核模块**。根链是：原厂 OTA 的 stock boot
→ 官方 Magisk 31.1 App 修补 → 写 `boot_b`。`busfreq-imx8mq.ko` 是后续 DDR 研究时从
原厂 vendor_boot 解包出来做只读反汇编的模块，不是 root 的运行依赖，更不需要刷它。

因此公开版只提供：

- `busfreq-imx8mq.ko` 的名称、author、license=GPL、vermagic、SHA-256；
- 它管理哪些 sysfs 节点、支持哪些频率档位的机制笔记；
- 从**自己**的合法固件包提取模块的方法说明，而不是模块二进制本身。

如果未来有自写的 GPL 兼容 patch/模块，应先明确许可证、源码、构建脚本及对应源码义务
再另行发布；不要在文档仓库里顺手塞入 Sony 的二进制。

## 公开前自查

- 不提交任何前述类别；使用仓库根 `.gitignore` 拦截常见扩展名/密钥/日志名。
- 对要提交的文本用 grep 扫描自己的设备序列号、key 的 ASCII/hex、用户名/绝对路径、
  “忘了删的日志”。
- 不要把“从自己设备拿到的 key/固件”做成 Release 附件、Git LFS、Gist 或 issue 评论。
- 若曾误提交：立即删仓、轮换可轮换的凭据、重建干净的 git 历史；已经公开的 key 要视为
  泄露，不要只做一次 `git rm` 就当作没发生。GitHub 仍可能有缓存/分叉。
