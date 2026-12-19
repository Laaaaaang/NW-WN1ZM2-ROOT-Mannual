# NW-WM1ZM2 Android 11 / 1.03.00：解锁后的 Magisk root 流程

## 前提与警告

- 本文假设设备**已经解锁**。未解锁设备请勿照做，本仓库不提供绕过锁的方法。
- 仅测试了 NW-WM1ZM2 / `1.03.00` / 当前槽 `b` / `icx1298` 平台。
- 先完整备份个人数据。刷错槽、刷错版本或中途断电可能需要重新下载固件，甚至送修。
- 操作者应只处理自己拥有并获授权的设备。下面所有路径里的镜像和密钥都**本地自备**。

开始前检查：

```text
adb shell getprop ro.boot.vbmeta.device_state   # unlocked
adb shell getprop ro.boot.verifiedbootstate     # orange
adb shell getprop ro.boot.slot_suffix           # _b
adb shell getprop ro.build.display.id           # 1.03.00
```

## 1. 从自己的官方固件取得原厂 boot.img

我们的测试机使用 Sony 官方 `NW-WM1ZM2_0000_V1_03_00_NW_WM_FW.upg`。不要从第三方网盘
下载来源不明的镜像。固件的外层格式、密钥来源和注意点见
[firmware-key-method.md](firmware-key-method.md)。仓库不收录固件、key 或通用解密程序。

得到校验通过的标准 Android OTA ZIP 后，需要从其中的 `payload.bin` 提取 `boot` 分区。
我们在主机侧使用官方开源项目 `vm03/payload_dumper` 的 Go 版本（上游链接见 NOTICE），
只提取所需分区：

```text
payload-dumper-go -p boot -o stock_1.03.00 payload.bin
```

期望得到一个完整的 `boot.img`。在测试的 0000 / 1.03.00 固件上：

- 文件大小：`67108864` 字节（64 MiB）
- 前 8 字节：`ANDROID!`
- boot header version：`3`
- SHA-256：`22fd2acdc840b85b3ab1ee2c7d40f14b16f1f45a89d599c7298feb9435224bb1`

如果是从不同地区 SKU 或不同版本提取的 `boot.img`，哈希会不同；必须确认它对应设备当前
系统。**不要刷另一个版本的 boot 来试。** 保留一份原厂镜像用于恢复，但只放本机。

## 2. 用 Magisk 修补原厂 boot

安装官方 Magisk v31.1（versionCode 31100）。我们当时把官方 APK 直接安装到设备，
然后在手机上的 Magisk App 里修补：

1. 把**原厂** `boot.img` 复制到设备存储，例如 `Download/boot.img`。
2. 打开 Magisk App → Home 的 **Install** → **Patch firmware / image**。
3. 选择 **Select from storage**，选原厂 `boot.img`。
   - 这一版 App 的 “Enter image URL” 只接受 HTTPS；当时直接用文件选择器。
   - 我们遇到 DocumentsUI 卡片单击不生效，最后用键盘 `TAB` 把焦点移到文件卡片、
     `ENTER` 确认。此现象仅供参考。
4. 等待界面显示 **Installation - Done!**，输出文件通常叫
   `magisk_patched-31100_<随机串>.img`，大小同样是 64 MiB。

测试得到的修补镜像 SHA-256：
`a2972ea528a6bc1f23f30ccb46940f72e21d1330313835dc3f6635b4bda00c85`

注意：不同的 Magisk 版本、apk 或原厂固件会得到不同结果；哈希只用于核对测试数据点。
**不要上传原厂 boot 或修补后的 boot 到公共仓库/网盘**，里面含 Sony 的代码。

## 3. 只把修补镜像写入当前槽的 boot_b

进入 bootloader：

```text
adb reboot bootloader
```

等约 15 秒。测试机上 Windows 原生 `fastboot.exe` 没有枚举到 Sony 的 fastboot gadget
`0525:a4a5`，所以用仓库里的原创 [tools/fb_usb.py](../tools/fb_usb.py) 通过 libusb
直接通信。该脚本是 Windows Python 版本，需要你自己的 `libusb-1.0.dll`：

```powershell
$env:LIBUSB_PATH = 'D:\Tools\libusb-1.0.dll'   # 改成你自己的 libusb 路径，不随仓库分发

python tools/fb_usb.py list
python tools/fb_usb.py getvar product
python tools/fb_usb.py getvar unlocked
python tools/fb_usb.py getvar current-slot
python tools/fb_usb.py getvar partition-size:boot_b
python tools/fb_usb.py getvar slot-unbootable:b
```

在测试机上应为：`product=NXP i.MX`、`unlocked=yes`、`current-slot=b`、
`boot_b` 大小 `0x4000000`、槽 b `unbootable=no`。确认后才能继续：

```powershell
python tools/fb_usb.py flash boot_b D:\path\to\magisk_patched-31100_xxxx.img
python tools/fb_usb.py cmd reboot
```

**只写当前活动槽且已验证可启动的 `boot_b`。** 不要写 `bootloader`、`vbmeta`、分区表或
另一槽的 boot。若当前槽不是 b，先停下核对，不要照抄命令。如果原生 fastboot 在你的系统
能正常识别，也可用官方平台的 fastboot，效果相同；本仓库不捆绑 adb/fastboot/libusb。

## 4. 首次启动、授权 Shell 并验证

等设备启动完成（首次可能比平时慢）。解锁后的启动状态仍是 `verifiedbootstate=orange`，
SELinux 应为 `Enforcing`。root 二进制通常在 `/system/xbin/su`，`su -v` 返回
`31.1:MAGISKSU`。

如果 `adb shell su -c id` 一开始返回 `Permission denied`，这是 Magisk 拒绝未授权请求，
并不代表 root 没装上。在 Magisk App 里手动授权：

- 打开 Magisk → 底部 **Superuser** → 右下角 **＋（Grant Superuser）** → 选
  **Shell / com.android.shell** 勾选；
- 也可以等下一次 `su` 请求时在弹窗里允许。我们最终手动授权了 Shell，以便 adb 使用。

验证：

```text
adb shell su -c id
adb shell su -c magisk -v
adb shell getenforce
```

期望：

```text
uid=0(root) gid=0(root) groups=0(root) context=u:r:magisk:s0
31.1:MAGISK:R
Enforcing
```

还可以把 `tools/verify_root.sh` push 到设备临时目录后只读运行：

```text
adb push tools/verify_root.sh /data/local/tmp/verify_root.sh
adb shell chmod 755 /data/local/tmp/verify_root.sh
adb shell su -c /data/local/tmp/verify_root.sh
```

脚本会打印身份、启动状态、Magisk 版本和实际分区回读哈希；它不写任何分区。用完可删。

## 5. 取消 root / 恢复原厂 boot

1. 想彻底移除 Magisk：先在 Magisk App → Uninstall → **Complete Uninstall**（按 App 提示）。
2. 重启到 bootloader，确认 `current-slot` 仍是 b。
3. 只刷回**你自己**的 stock `boot_b`：

```powershell
adb reboot bootloader
# 等约 15 秒
python tools/fb_usb.py getvar current-slot
python tools/fb_usb.py flash boot_b D:\path\to\stock_1.03.00\boot.img
python tools/fb_usb.py cmd reboot
```

如果只刷回原厂 `boot_b` 就已经移除 root（Magisk 的修补在 boot 里），App 本身是否保留看
你是否卸载。**不要把原厂镜像或修补镜像发给我/上传到公共仓库。**

## 6. 后续 OTA 与注意点

- 系统更新可能替换 boot，从而失去 root；更新后要用新版本的原厂 boot 重新修补。
- 不要为了方便关闭 AVB/校验，也不要改 bootloader 分区；本次流程只改 `boot_b`。
- 研究过程中若临时动过另一槽，必须用**同版本原厂**镜像恢复并确认 `unbootable=no` 后再把
  活动槽切回已验证的槽。不要拿没验证过的镜像是“试试看”。
- 我们另外测试过临时 Linux boot 走槽 A；Sony 原厂布局导致其无法成功启动，最终恢复了
  原厂 boot/dtbo/vendor_boot/vbmeta 到槽 A。该实验不是 root 所必需，不建议复现。
