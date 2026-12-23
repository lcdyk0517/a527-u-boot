# U-Boot for Helegaly ActionPi (A527-PRO2)

基于开源 `radxa/u-boot`（`cubie-aiot-v1.4.6` 分支，当前基线 commit `4c7078c`），包含
A527-PRO2 / ActionPi 板级适配和启动修复。

## 目录说明

- `configs/sun55iw3p1_actionpi_defconfig`：ActionPi 专用默认配置
- `board/sunxi/`、`common/bootm.c`、`drivers/video/drm/`、`drivers/sunxi_power/`：板级适配、显示/充电与启动修复
- `prebuilt/`：构建和打包依赖的预编译文件
- `boot_package-a527-pro2.cfg`：`boot_package` 打包配置
- `../device-a527/configs/a527_pro2/`：板级 `uboot-board.dts` 与 `sys_config.fex`
- `../out-a527/`：构建输出目录

## 源码改动

`board/sunxi/sunxi_replace_fdt.c` 修复 `sunxi_get_dtb()`：

- 原先默认存在名为 `dtb` 的分区，ActionPi 分区表没有该分区；
- 原先从环境变量 `boot_normal` 的第 3 个空格字段取加载地址，ActionPi 的
  `boot_normal=setenv m3 1;saveenv;sunxi_flash read 45000000 boot;...` 会解析失败；
- 现在没有 `dtb` 分区时，直接从 `boot` 分区 Android boot header 计算 DTB 偏移，
  读取 DTB 到 `CONFIG_SUNXI_FDT_ADDR (0x44000000)` 并校验，同时补了空指针保护。

`sun55iw3p1_actionpi_defconfig` 配置：

- 关闭 `CONFIG_DISTRO_DEFAULTS`：使用全志 `sunxi_replace_fdt_v2` 的 DTB 替换/传递流程；
- 开启 `CONFIG_AW_DRM`、`CONFIG_DM_VIDEO`、`CONFIG_BACKLIGHT_PWM`、`CONFIG_AW_DRM_DSI`、
  `CONFIG_AW_DRM_PANEL`、`CONFIG_PANEL_DSI_GENERAL`：U-Boot 初始化 ActionPi 的 DSI 面板；
- 开启 `CONFIG_SUNXI_BMU`：读取 AXP2202 电量并进入关机充电模式。

显示与充电动画从 FAT `boot` 分区读取 `logo.bmp`、`logo_kernel.bmp`、
`battery_0.bmp`~`battery_5.bmp`、`battery_fail.bmp`；U-Boot 原生日志/充电帧与
内核通过 `booting-x` 帧缓冲平滑衔接。

## 预编译文件（prebuilt）

| 文件 | 来源 | sha256 |
| --- | --- | --- |
| `prebuilt/boot0_sdcard.bin` | 全志 Boot0 二进制（ActionPi 原厂 boot0） | `5f9559df131c60ece56026a6461f494cbd796caa0aa230f3766317c3a2fe1394` |
| `prebuilt/bl31-a527.bin` | 全志/Radxa BSP 预编译 BL31（`device-a527/bin/bl31.bin`） | `66b1a8ed2dc6edf3689b2f592a01a9ef91c79c423441d2ed678d1621d1a0d15f` |
| `prebuilt/scp-a527-a527_pro2.bin` | 由 `arisc` 源码编译的 SCP 固件（预编译副本） | `36d1f9826b7c3f47c25bbb0768b9ee5467f0ca75728b94a1eb7a490ba4cd3608` |
| `prebuilt/board.dtb` | ActionPi 板级 DTS 编译出的 DTB | `c18e8310acb900b27f911342a0a46fad0c46396af71e698304725ad7e1348bf7` |
| `prebuilt/bootarea-orig-18m.img` | 原 18 MiB bootarea 基底（保留 GPT 分区表） | `a68a7cdc35ba392e7fb068e6ebf6a1bb148acd022e94ac38e29392ad13773f0c` |

说明：`boot0` 和 `bl31` 是 Allwinner BSP 预编译 blob，不在此仓库源码构建；
`u-boot` 主程序、SCP、board DTB 由源码构建或由源码生成。

## 工具链

```sh
export ARCH=arm
export CROSS_COMPILE=/home/lcdyk/a527/uboot-bsp/toolchains/gcc-linaro-7.2.1-2017.11-x86_64_arm-linux-gnueabi/bin/arm-linux-gnueabi-
export UBOOTVERSION=2018.07-17-aw2501
```

## 构建 U-Boot

```sh
cd /home/lcdyk/a527/uboot-bsp/src
mkdir -p /tmp/bin

make ARCH=arm CROSS_COMPILE=$CROSS_COMPILE sun55iw3p1_actionpi_defconfig

make ARCH=arm CROSS_COMPILE=$CROSS_COMPILE \
  DTS_PATH=arch/arm/dts \
  LICHEE_CHIP_CONFIG_DIR=/tmp \
  LICHEE_PLAT_OUT=/tmp \
  TARGETDIR=/tmp \
  LICHEE_BOARD_CONFIG_DIR=/home/lcdyk/a527/uboot-bsp/device-a527/configs/a527_pro2 \
  EXTRA_CFLAGS="-Wno-attributes -Wno-array-bounds -Wno-maybe-uninitialized -Wno-misleading-indentation" \
  -j4 all
```

生成 `u-boot-sun55iw3p1.bin`。

## 打包 boot_package

```sh
cd /home/lcdyk/a527/uboot-bsp/src
rm -f boot_package.fex
../tools/pack/pctools/linux/openssl/dragonsecboot -pack boot_package-a527-pro2.cfg
mv boot_package.fex ../out-a527/boot_package-a527-pro2.fex
cp u-boot-sun55iw3p1.bin ../out-a527/
```

## 生成 18 MiB bootarea

bootarea 结构：

- offset `0x2000`、`0x20000`：`boot0_sdcard.bin`
- offset `0xc00000`、`0x1004000`：`boot_package-a527-pro2.fex`
- 其余保留 GPT 与原始分区表内容

```sh
cd /home/lcdyk/a527/uboot-bsp/src
mkdir -p ../out-a527
python3 - <<'PY'
from pathlib import Path
base = Path('prebuilt/bootarea-orig-18m.img').read_bytes()
boot0 = Path('prebuilt/boot0_sdcard.bin').read_bytes()
pkg = Path('../out-a527/boot_package-a527-pro2.fex').read_bytes()
out = bytearray(base)
for off in (0x2000, 0x20000):
    out[off:off + len(boot0)] = boot0
for off in (0xc00000, 0x1004000):
    out[off:off + 0x1c0000] = b'\0' * 0x1c0000
    out[off:off + len(pkg)] = pkg
Path('../out-a527/a527-pro2-bootarea-18m.img').write_bytes(out)
PY
```

当前构建产物：

| 文件 | sha256 |
| --- | --- |
| `../out-a527/u-boot-sun55iw3p1.bin` | `2ca36888b8789ca16f3c68569d529addcd0ad86639513f16ccf3895be79bb01f` |
| `../out-a527/boot_package-a527-pro2.fex` | `5c8fb0c32ff26d838f34c34487e8e8f744775fd369f2c56ef1c1779a0caa2cfa` |
| `../out-a527/a527-pro2-bootarea-18m.img` | `2c1b73acf9c6d929de6a20e7da4d1f9dd917954b2aff867bc2ab72400bde76bc` |

## 写入设备

- `a527-pro2-bootarea-18m.img`：写入磁盘起始偏移 `0`（18 MiB，含 GPT 与 U-Boot）
- 内核 p3 镜像：写入磁盘偏移 `0x5400000`（84 MiB，96 MiB 分区）

## ActionPi LPDDR3 动态调频实验

在 `src/` 下运行以下命令，可单独生成实验用 SD boot0。原厂预编译文件保持不变。

```sh
mkdir -p ../out-a527
python3 tools/actionpi_boot0.py --mhz 840 ../out-a527/boot0-dfs-840.bin
```

工具只接受匹配 SHA-256 的原厂启动文件，输出路径必须是新文件。制作测试镜像时，
在前面的 Python 打包示例中改用 `Path('../out-a527/boot0-dfs-840.bin').read_bytes()`
作为 `boot0`。请保留原启动卡和串口恢复条件。

| 峰值 MHz | SCP ID 0 / 1 / 2 / 3，单位 MHz |
|---:|---|
| 744 | 744 / 496 / 372 / 248 |
| 792 | 792 / 528 / 396 / 264 |
| 840 | 840 / 560 / 420 / 280 |
| 864 | 864 / 576 / 432 / 288 |

工具设置 `dram_clk`、`dram_para[24]`（本板 FEX 的 `dram_tpr2`）和
`dram_para[30]`（`dram_tpr13`）的 bit 2，再更新 eGON 校验值。原 bootpara
与新校验值不匹配时，boot0 从头训练，U-Boot 保存该板的参数。不要为了消除不匹配而
手动把旧训练记录关联到新 boot0。首次启动后检查 `/proc/device-tree/dram` 和
`/sys/class/devfreq/3120000.dmcfreq/`。驱动默认选择 `performance`。

单板测试中 876、888 和 900 MHz 的自动训练结果均发生内存数据错误。即使能够进入系统，
也需要验证逐字读写、负载下切频和多次重启。不要跨板复用训练缓存或直接套用单板延迟值。
