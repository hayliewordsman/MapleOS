# BoardConfig.mk for JPay JP5S (Rockchip RK3188 + RK616, Android 4.2.2 / CM 10.1)
# Target: mUI legacy 0.1 (wipe-and-replace tablet build, no telephony/SMS)

TARGET_NO_BOOTLOADER := true
TARGET_NO_RADIOIMAGE := true
TARGET_NO_TELEPHONY := true

# CPU / Architecture (Rockchip RK3188 Quad-Core ARM Cortex-A9)
TARGET_ARCH := arm
TARGET_ARCH_VARIANT := armv7-a-neon
TARGET_CPU_ABI := armeabi-v7a
TARGET_CPU_ABI2 := armeabi
TARGET_CPU_SMP := true
ARCH_ARM_HAVE_TLS_REGISTER := true
TARGET_BOARD_PLATFORM := rk30xx
TARGET_BOARD_PLATFORM_GPU := mali-400mp4
TARGET_BOOTLOADER_BOARD_NAME := rk30sdk

# Kernel (prebuilt from working jailbroken JP5S dump — Linux 3.0.36+)
# Populated by device/jpay/jp5s/extract-files.sh
TARGET_PREBUILT_KERNEL := device/jpay/jp5s/prebuilt/kernel.img
BOARD_KERNEL_CMDLINE := console=ttyFIQ0 androidboot.console=ttyFIQ0 init=/init initrd=0x62000000,0x00800000 mtdparts=rk29xxnand:0x00002000@0x00002000(misc),0x00006000@0x00004000(kernel),0x00006000@0x0000a000(boot),0x00010000@0x00010000(recovery),0x00020000@0x00020000(backup),0x00040000@0x00040000(cache),0x00200000@0x00080000(userdata),0x00002000@0x00280000(kpanic),0x00100000@0x00282000(system),-@0x00382000(user)
BOARD_KERNEL_BASE := 0x60400000
BOARD_KERNEL_PAGESIZE := 16384

# Partition sizes (override with exact values from your JP5S `parameter` file!)
BOARD_BOOTIMAGE_PARTITION_SIZE := 16777216
BOARD_RECOVERYIMAGE_PARTITION_SIZE := 33554432
BOARD_SYSTEMIMAGE_PARTITION_SIZE := 805306368
BOARD_USERDATAIMAGE_PARTITION_SIZE := 2147483648
BOARD_FLASH_BLOCK_SIZE := 131072
TARGET_USERIMAGES_USE_EXT4 := true

# Graphics / SurfaceFlinger (Mali-400 MP4 + RK616 LVDS/MIPI bridge)
USE_OPENGL_RENDERER := true
BOARD_EGL_CFG := device/jpay/jp5s/egl.cfg
BOARD_USE_LCDC_COMPOSER := false
TARGET_RUNNING_WITHOUT_SYNC_FRAMEWORK := true
HWUI_COMPILE_FOR_PERF := true

# Wi-Fi & Wi-Fi Direct (required for mapl share & LocalTalk)
# Update WPA_SUPPLICANT_VERSION / WIFI_DRIVER_MODULE_NAME after inspecting stock dump
BOARD_WPA_SUPPLICANT_DRIVER := NL80211
WPA_SUPPLICANT_VERSION := VER_0_8_X
BOARD_WPA_SUPPLICANT_PRIVATE_LIB := lib_driver_cmd_bcmdhd
BOARD_HOSTAPD_DRIVER := NL80211
BOARD_HOSTAPD_PRIVATE_LIB := lib_driver_cmd_bcmdhd
BOARD_WLAN_DEVICE := bcmdhd
WIFI_DRIVER_MODULE_PATH := "/system/lib/modules/wlan.ko"
WIFI_DRIVER_MODULE_NAME := "wlan"

# Bluetooth (BlueDroid in Android 4.2.2)
BOARD_HAVE_BLUETOOTH := true
BOARD_HAVE_BLUETOOTH_BCM := true

# Audio (RK616 codec)
BOARD_USES_ALSA_AUDIO := false
BOARD_USES_TINY_ALSA_AUDIO := true

# Recovery (CWM / TWRP for RK3188 JP5S)
TARGET_RECOVERY_PIXEL_FORMAT := "RGBX_8888"
BOARD_HAS_NO_SELECT_BUTTON := true
BOARD_USE_CUSTOM_RECOVERY_FONT := \"roboto_15x24.h\"
TARGET_RECOVERY_FSTAB := device/jpay/jp5s/fstab.rk30board

# Multi-user tablet support
BOARD_HAS_LARGE_FILESYSTEM := true
