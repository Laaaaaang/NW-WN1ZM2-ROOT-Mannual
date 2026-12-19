# Sony NW-WM1ZM2（金砖二代）解锁后 Magisk root 与 DDR 研究笔记

这是一份中文的个人设备安全研究/维护记录，不是 Sony 官方文档。测试范围仅限：

- **NW-WM1ZM2**，Android 11，系统版本 **1.03.00**
- 设备**原本已经由机主解锁 bootloader**（`ro.boot.vbmeta.device_state=unlocked`）
- 当前槽 `b` 为已验证可启动的 Android，SELinux `Enforcing`

本仓库只包含原创的文字说明和检查脚本。**不包含 Sony 固件、原厂或修补后的 boot 镜像、
APK、内核模块、设备序列号、设备 updater key、解密后的固件或可直接复制使用的完整提权
payload。** 详见 [哪些内容没有公开](docs/not-published.md)。

> 仅用于你合法拥有并获授权研究的设备。刷机有变砖/丢数据风险；解锁和修改设备可能影响
> 保修或违反厂商条款。公开利用/逆向资料在部分辖区可能有额外法律限制，见下方“边界”。

## 文件索引

| 路径 | 内容 |
|---|---|
| [docs/root-magisk-wm1zm2.md](docs/root-magisk-wm1zm2.md) | 解锁后的完整 Magisk root 流程、校验、取消 root |
| [docs/firmware-key-method.md](docs/firmware-key-method.md) | 如何理解固件包、设备 updater key 的来源和用途（不含 key/解密器） |
| [docs/ddr-frequency-notes.md](docs/ddr-frequency-notes.md) | 原厂 DDR busfreq 调频机制调查：能否降频、节点语义与风险 |
| [docs/not-published.md](docs/not-published.md) | 明确没有上传的受保护/敏感内容，以及原因 |
| [NOTICE.md](NOTICE.md) | 上游项目、CVE、商标与第三方工具链接 |
| [tools/fb_usb.py](tools/fb_usb.py) | 经 libusb 直接使用 fastboot 协议的原创小工具（原厂 fastboot 曾识别不到 Sony gadget 时使用） |
| [tools/verify_root.sh](tools/verify_root.sh) | 只读验证 Magisk、SELinux、启动状态与分区哈希 |
| [tools/read_ddr_status.sh](tools/read_ddr_status.sh) | 只读查看 busfreq/CPUFreq/温度的诊断脚本 |

## 流程速览

1. **从自己合法取得的同版本官方固件中取得 stock boot**。本机测试的是
   `NW-WM1ZM2_0000_V1_03_00_NW_WM_FW.upg`。固件包的解包/密钥来源见
   [firmware-key-method.md](docs/firmware-key-method.md)；仓库不提供固件或通用解密器。
2. 用 **Magisk v31.1（31100）官方 App** 的 “Patch firmware / image → Select from
   storage” 修补原厂 `boot.img`，得到 `magisk_patched-31100_*.img`。
3. 通过 fastboot 将修补镜像只写入当前活动槽的 `boot_b`；重启后安装/打开 Magisk，
   授权 `Shell (com.android.shell)`，用 `su -c id` 验证 `uid=0(root)`。
4. 如需取消 root，刷回自己的 stock boot；不要上传或分发这两个镜像。

具体命令、验证值和恢复方法见 [root 教程](docs/root-magisk-wm1zm2.md)。

## 边界

- 这不是 bootloader 解锁教程，也不绕过 Sony 的签名/锁。它从“机主已经把设备解锁”开始。
- **不要上传固件、镜像、APK、`.ko` 模块、密钥、带序列号的日志。** 官网可下载不等同于
  授权再分发；`license=GPL` 的模块也需要同时满足 GPL 的源码等义务。
- CVE-2024-31317 和固件密钥来源属于安全研究内容。本仓库只保留方法级说明并链接公开上游，
  不包含我们实际使用过的 Zygote 注入 payload、`KeyProbe` APK/Java、设 key 的脚本。
  这些代码是否适合公开取决于用途和辖区；完整链仍属于双用途研究，不是法律意见。
- 本文/脚本按“现状”提供，不保证适配其他固件版本、地区 SKU 或其他设备；操作前先备份。

## 已验证结果（仅作数据点）

在测试机上，刷入后重启、锁屏、卸载临时研究 App 并清理测试文件后仍得到：

```text
$ adb shell su -c id
uid=0(root) gid=0(root) groups=0(root) context=u:r:magisk:s0

$ adb shell su -c magisk -v
31.1:MAGISK:R
```

原厂 `boot.img`（0000 / 1.03.00）SHA-256：
`22fd2acdc840b85b3ab1ee2c7d40f14b16f1f45a89d599c7298feb9435224bb1`

Magisk 31.1 修补后实际 `boot_b` 回读 SHA-256：
`a2972ea528a6bc1f23f30ccb46940f72e21d1330313835dc3f6635b4bda00c85`

哈希只用于确认“自己手里的文件”是否匹配。**镜像本身不在仓库里**；如果哈希不同，不要刷。
