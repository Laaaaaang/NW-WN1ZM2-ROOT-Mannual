# 金砖二代 DDR 内存降频调查笔记

调查范围：NW-WM1ZM2 / Android 11 / `1.03.00` / 已解锁并 root。**只读检查，未写频率或
电压节点，未改 boot。** 结论：自动 DDR 调频存在，但原厂没有“手动固定到低频”的正常
接口；当前机器即使息屏也仍停在 HIGH，强制降档需改内核/驱动，属于实验性操作。

## 1. 当前内存控制通路

- `/sys/class/devfreq` 为空；不能用通用 devfreq 节点来调这台机器的内存。
- `/sys/devices/platform/3d400000.memory-controller` 的 compatible 是
  `fsl,imx8mp-ddrc`，但未绑定 driver（没有 driver 链接）。
- 真正调 DDR 的是 `/sys/devices/platform/busfreq`：
  - platform driver：`imx_busfreq`
  - 内核模块：`busfreq_imx8mq`
  - DT compatible：`fsl,imx_busfreq`
  - 模块内 source 标识：`drivers/soc/imx/busfreq-imx8mq.c`
- 驱动通过 EL3 的 Arm SMC 完成真正切换：
  `FSL_SIP_DDR_DVFS = 0xc2000004`；Linux 同时更新 DDRC/PLL/NOC/AHB/AXI 的时钟树。
  只改某个普通时钟节点不能可靠改实际 DDR 频率。
- 设备树里有布尔属性 `enable-ddr-400mts`、`enable-gic-100mts`（均为 presence/0 长度）。
  从原厂 vendor_boot ramdisk 提取的模块反汇编可确认这两个开关在测试机上都为 true。

## 2. 原厂 sysfs 的当前值

root 读 `/sys/devices/platform/busfreq/enable`（实际是“启用/状态”接口，不是频率文件）：

```text
Bus frequency scaling is enabled.
low mode:0, audio mode:0, high mode:1
low count:0, audio count:0, high count:4
current mode:0
```

`current mode:0` = HIGH；`high_count=4` 表示有 4 个内核客户端持有 high 请求。
屏幕亮着且 USB ADB 连接时多次采样都是 high_count=4。

短暂息屏观察（之后已恢复）：

| 时刻 | high_count | current mode |
|---|---:|---|
| Awake | 4 | 0 / HIGH |
| Asleep +1s | 2 | 0 / HIGH |
| Asleep +5s | 1 | 0 / HIGH |
| Asleep +12s | 1 | 0 / HIGH |
| 唤醒后 | 4 | 0 / HIGH |

息屏 12 秒仍未降到低档；最后 1 个 high 请求很可能由 USB/ADB 控制器持有（未拔线验证）。
驱动只有在 `high_count=0`（且无阻断）时才会进入 low/audio。

旁注：CPU cpufreq 是另一套。测试机 `scaling_min_freq = scaling_max_freq = 1200000`，
可用档位 `1200000 1600000 1800000`；原厂已经把 CPU 限在 1.2GHz。这不是 DDR 频率。

## 3. 档位与模块结构

从原厂 `vendor_boot.img` 解包出的 ramdisk 里有很多 `lib/modules/*.ko`；其中关键的是
`busfreq-imx8mq.ko`。**它是 DDR 调频研究需要的模块，不是 root 所需模块，仓库不收录
这个二进制**；只记录可公开的元数据：

| 字段 | 值 |
|---|---|
| filename | `lib/modules/busfreq-imx8mq.ko` |
| author | `NXP Semiconductor, Inc.` |
| license (modinfo) | `GPL` |
| vermagic | `5.4.191-g094d8229ff34-ab56 SMP preempt mod_unload modversions aarch64` |
| SHA-256 (测试机提取的二进制) | `037e377b00b9e39261876a2040b1e7dc8322e886b4e09280ca514b32a178b79e` |

注意：`license=GPL` 不等于可以只丢一个 `.ko`。分发还应满足 GPL 的许可证、版权声明和
对应源码提供等义务；目前没有 Sony 这次构建的完整对应源码，所以本仓库只放元数据/说明。

反汇编并结合公开的 [NXP linux-fslc busfreq 参考源码](https://github.com/Freescale/linux-fslc/blob/5.4-2.3.x-imx/drivers/soc/imx/busfreq-imx8mq.c)：

- `set_high_bus_freq()` 用 FSP index 0；NXP 定义 `HIGH_FREQ_3200MTS = 0x0`
  （DDR 3200 MT/s 数据速率档；不是 3200MHz 时钟）。
- 启动时驱动通过 SMC `FSL_SIP_DDR_DVFS, 0x11, i` 向 ATF 查询 FSP 表。
- Sony 的模块比公开旧源码新：有独立 `audio_bus_mode_fsp_index` 与 `ddr_400mts` 开关；
  反汇编确认 `audio_index = low_index - 1`，`ddr_400mts=true`。
- NXP 参考定义有 `AUDIO_FREQ_400MTS = 0x1`、`LOW_BUS_FREQ_100MTS = 0x2`。
  结合 Sony 的 FSP 查询逻辑，可判断高档是 3200 MT/s 档，audio/low 是约 400/100 MT/s
  档；精确名义值由 ATF 回报的 fsp_table 决定，sysfs 没有直接暴露该表。

这些数字与结论来自模块反汇编和公开参考源码；本仓库未分发或推荐回刷修改过的模块。

## 4. `/sys/devices/platform/busfreq/enable` 的写入语义

root 可写（0644），但反汇编 store 逻辑只检查首字节：

- 写 `"0"`：如果自动调频原来开着，先调用 `set_high_bus_freq()`，然后
  `bus_freq_scaling_is_active=0`。即**关闭自动调频并强制留在 HIGH 档**，不是降频。
- 写 `"1"`：`is_active=1`，先回 high，再延迟调度 daemon；`high_count>0` 时不会降。
- 其它值：不处理。

因此**不要用 `echo 0 > enable` 省电**。驱动没有其它频率节点或 module params，
`/sys/kernel/debug` 也不可用（挂载返回 ENODEV）。

## 5. 可行性与风险

1. **不改系统**：只能依靠原厂自动调频。理论上电池供电且没有 high 请求时可进 low，
   音频客户端持有 audio 请求时可进 audio；带 USB/ADB 息屏时测试机没有自动降。
   这是否适合你取决于场景，先做无损的拔线息屏测试，不要直接改内核。
2. **强制固定低档**：需要实验性修改 `busfreq_imx8mq.ko`/内核/ATF 交互，例如增加
   force-mode 或改 FSP 选择。DDR 切换由 EL3 固件执行，时序不对可能冻屏、重启或
   丢数据；必须保留原厂 boot 恢复。不是普通调频旋钮，也没有在上传仓库中提供补丁。
3. 本次仅只读诊断。临时脚本已清理，设备屏幕已恢复调查前状态，boot 未改。

可自行运行 [tools/read_ddr_status.sh](../tools/read_ddr_status.sh) 只读复现状态。
先 `adb push` 到设备的 `/data/local/tmp/read_ddr_status.sh` 并 `chmod 755`，再执行
`adb shell su -c /data/local/tmp/read_ddr_status.sh`。它不打开、不写入 `enable`。
