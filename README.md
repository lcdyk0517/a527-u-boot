# ActionPi A527 U-Boot

A527-PRO2 / Helegaly ActionPi 的开源 U-Boot 构建目录。

- `src/`：U-Boot 源码（`radxa/u-boot` 基线，含 ActionPi 适配与修复）
- `src/README.md`：目录说明、预编译 blob 来源、构建、打包与 bootarea 生成步骤
- `src/configs/sun55iw3p1_actionpi_defconfig`：ActionPi 默认配置
- `src/prebuilt/`：预编译依赖（boot0、BL31、SCP、board DTB、bootarea 基底）
- `out-a527/`：最终构建输出（`u-boot-sun55iw3p1.bin`、`boot_package-a527-pro2.fex`、`a527-pro2-bootarea-18m.img`）

完整构建说明见 [`src/README.md`](src/README.md)。
