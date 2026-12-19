# 固件格式与设备 updater key：方法级笔记

本文只解释“为什么、从哪个接口、数据长什么样”，用于说明原厂 boot 的来源。
**不包含真实 key、解密后的固件、Sony APK、完整固件解密器或可工作的提权/注入代码。**

## 1. 需要先理解的目标

解锁 bootloader 只解除启动校验，并没有提供 root。要在 1.03.00 上做 Magisk root，需要
一份与系统同版本的 stock boot 来修补。它可以从 Sony 官方 OTA 固件包里提取，但外层
`.upg` 是加密的。我们研究的是**自己设备上已存在的 key**如何被 Sony 自己的升级组件使用；
不是破解 Sony 的服务器，也不是发布密钥。

## 2. `.upg` 外层格式（0000 / 1.03.00 测试样本）

测试文件 `NW-WM1ZM2_0000_V1_03_00_NW_WM_FW.upg` 的布局：

- 开头是 ASCII `NWWM`。
- 文件头内有一段 ASCII 十六进制 SHA-224，是**解密后明文**的摘要。
- 从偏移 `0x80`（128 字节）起到文件尾是密文；大小能被 16 整除。
- 使用 AES-256-CBC / PKCS#7：
  - 设备提供的 48 字节材料中，前 32 字节是 AES key，后 16 字节是 IV；
  - 解密后开头应为 ZIP 的 `PK\x03\x04`，且全文 SHA-224 应与文件头记录一致；
  - ZIP 里是 Android OTA 的 `payload.bin` 等条目，`payload.bin` 再按 OTA payload
    格式存放 boot/vendor_boot/dtbo/system 等分区。

这些是互操作性/取证观察。实际的 key 只在本地，未写入本仓库或任何日志提交。

## 3. Sony 自己的更新组件如何使用 key

本机系统里 `com.sony.walkman.systemupdater` 的 `UpdateProperties`（位于 Sony 的
`automagic` 系统应用内）的逻辑可以概括为：

1. 先尝试 `ISM.android.securestorage`/`ISecureStorage` 一类安全存储 HIDL（不同版本
   混淆名以设备实际 APK 为准），传入 48 个 `0x00` 字节请求读取；
2. 如果返回的 48 字节不是空/全零，就把它当成 key(32) + IV(16)；
3. 失败时才回退到 `IzmProperties.get("ro.updater.info")`。

测试机上：

- 直接从普通 `adb shell`/普通 app 读 Sony 私有 HIDL 会被 SELinux 拒绝；
- 我们放在 `system_app` 域时能访问 `IzmProperties`，但该属性返回的是 64 个 `0xFF`，
  不是有效 key（因此回退值不能用于解密）；
- 真正有效的 48 字节来自 `ISecureStorage`。要访问它需要处于 `priv_app` 等被 Sony 策略
  允许的域；`platform_app` 与 `system_app` 的 `find` 都被 SELinux 拒绝。

### 我们如何得到可调用该 HIDL 的进程上下文（仅研究思路）

这里利用的是公开的 Android 漏洞 **CVE-2024-31317**（Zygote 参数注入），不是 Sony
的签名绕过，也不是 bootloader 解锁漏洞。仓库**没有**提供我们使用的完整 payload。
公开研究入口与上游项目见 NOTICE；请阅读其许可证并只在自己设备上研究。

高层步骤：

1. Android Settings 的 `hidden_api_blacklist_exemptions` 设置可被 Zygote 解析为附加参数。
2. 在合适时机用受影响的系统进程（我们触发的是 Settings）拉起一个自定义 class 的
   `app_process`；参数可指定 UID/GID、SELinux `seinfo`、类名和 classpath 等。
3. 用本机助手 APK 提供 DEX 类（`system_app` 不能读取 `/data/local/tmp` 的
   shell_data_file DEX，所以放进了安装后的 APK classpath），并可通过反射调用
   Sony generated HIDL 的 `getService`、`get(ArrayList<Byte>)`。
4. 先以 `system_app` 验证可访问 `IzmProperties`；后改用带 `privapp` 的 `seinfo`
   才拿到 `priv_app`，从而成功访问 `ISecureStorage` 并读到 48 字节。
5. 操作结束立即恢复 `hidden_api_blacklist_exemptions=null`，卸载临时 App 并**重启**
   清除 Zygote 重定向，否则新 app 进程可能被劫持到助手类。

**没有公开的部分**：`KeyProbe.java`、编译后的 DEX/APK、设置注入的 shell 脚本、
Zygote payload、签名 keystore、实际读到的 key/IV、解密脚本、解密后的 ZIP、原厂
`automagic.apk`/反编译目录等。它们能直接复制出一条对其他设备滥用的链路，或者包含
Sony 版权/敏感材料，因此留在本机。

## 4. 从密钥到 stock boot

有了自己设备的 key 后，可在主机用标准 AES-CBC 解密得到 OTA ZIP；先核对 SHA-224。
然后按 AOSP OTA payload 格式提取。我们使用上游 `payload-dumper-go`，只提取 boot：

```text
payload-dumper-go -p boot -o stock_1.03.00 payload.bin
```

在 0000 / 1.03.00 上得到 64 MiB、`ANDROID!`、header v3 的 `boot.img`，再用 Magisk
修补。具体步骤和期望哈希见 [root 教程](root-magisk-wm1zm2.md)。

## 5. 为什么不直接发布 key 或解密器

- 设备相关的 key 是敏感凭据/保密材料，不是可公开的“配置文件”。
- 固件、Sony APK 和内核模块是受版权保护/带许可证的第三方内容；“官方免费下载”不等于
  可以任意再分发。
- 通用固件解密器/利用链可能触及技术措施规避、未授权访问工具和平台规则。即使这里是
  自有设备研究，公开时的法律风险也显著高于纯文字/原创检查脚本。

所以本仓库公开方法与结构，**不公开可直接复用的武器化代码和任何 Sony 材料**。
