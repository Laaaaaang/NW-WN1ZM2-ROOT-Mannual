# NOTICE / 参考来源与商标

本仓库只包含原创文字与检查脚本；不包含下列项目的代码、固件或二进制，除非另有明确说明。

## 漏洞与公开上游

- **CVE-2024-31317**：Android Zygote 参数注入的公开研究。  
  <https://nvd.nist.gov/vuln/detail/CVE-2024-31317>
- `maniac79/wm1am2-eu-volume-unlock`：在 WM1AM2 上利用 Android hidden API exemption /
  Zygote 参数注入并访问 Sony `IzmProperties` 的公开研究。我们只借鉴了公开思路，未打包其
  代码或 Sony 的 APK；其许可证/版权归上游。  
  <https://github.com/maniac79/wm1am2-eu-volume-unlock>
- 本机实际 Sony 组件的分析来自设备自带 `com.sony.walkman.systemupdater`（`automagic`）。
  具体 APK、反编译源码、`UpdateProperties` 原文和生成的 HIDL stub 不在本仓库。

## Root 工具

- **Magisk / MagiskSU**（topjohnwu）：官方 GPL 项目；请从官方 GitHub Releases 下载，
  本仓库不重发 APK。  
  <https://github.com/topjohnwu/Magisk>
- `payload_dumper` / `payload-dumper-go`（vm03 等）：用于从自己的 OTA payload 提取
  `boot.img`。本仓库不包含二进制。  
  <https://github.com/vm03/payload_dumper>
- Android platform-tools、libusb：用户自备；`tools/fb_usb.py` 需要用户本地的
  libusb-1.0 运行库，仓库不分发该 DLL。

## NXP DDR busfreq 参考

- `Freescale/linux-fslc` 的 `drivers/soc/imx/busfreq-imx8mq.c`（参考版本比 Sony 实际模块旧，
  仅用于理解 SMC/频率档位/时钟树；实际 Sony 模块只做了本机只读反汇编）。  
  <https://github.com/Freescale/linux-fslc/blob/5.4-2.3.x-imx/drivers/soc/imx/busfreq-imx8mq.c>

## 商标

Sony、Walkman、NXP 等名称/商标归其各自权利人。本仓库与 Sony、NXP 或上述上游作者无
关联、未获其赞助或背书。第三方名称只用于说明兼容/研究对象。

## 许可

本仓库中原创的文档、脚本和辅助代码采用根目录 `LICENSE` 的 MIT 许可；第三方名称、事实
数据与其各自权利不受此改变。引用/链接上游不代表本仓库包含其代码。
