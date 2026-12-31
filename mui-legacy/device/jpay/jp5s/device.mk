# device.mk for JPay JP5S — mUI legacy 0.1 (Tablet, Wi-Fi only, Multi-user)

LOCAL_PATH := device/jpay/jp5s

# Tablet-only hardware features (explicitly NO telephony or SMS)
PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/tablet_core_hardware.xml:system/etc/permissions/tablet_core_hardware.xml \
    frameworks/native/data/etc/android.hardware.wifi.xml:system/etc/permissions/android.hardware.wifi.xml \
    frameworks/native/data/etc/android.hardware.wifi.direct.xml:system/etc/permissions/android.hardware.wifi.direct.xml \
    frameworks/native/data/etc/android.hardware.bluetooth.xml:system/etc/permissions/android.hardware.bluetooth.xml \
    frameworks/native/data/etc/android.hardware.touchscreen.multitouch.jazzhand.xml:system/etc/permissions/android.hardware.touchscreen.multitouch.jazzhand.xml \
    frameworks/native/data/etc/android.hardware.usb.host.xml:system/etc/permissions/android.hardware.usb.host.xml \
    frameworks/native/data/etc/android.hardware.usb.accessory.xml:system/etc/permissions/android.hardware.usb.accessory.xml \
    frameworks/native/data/etc/android.software.sip.voip.xml:system/etc/permissions/android.software.sip.voip.xml

# Rootfs / init / fstab / EGL
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/init.rk30board.rc:root/init.rk30board.rc \
    $(LOCAL_PATH)/fstab.rk30board:root/fstab.rk30board \
    $(LOCAL_PATH)/egl.cfg:system/lib/egl/egl.cfg

# Device overlays (JP5S screen, multi-user, no-telephony, Canadian English)
DEVICE_PACKAGE_OVERLAYS += $(LOCAL_PATH)/overlay

# Tablet characteristics & AAPT density buckets (7-inch 160-213dpi mdpi/tvdpi/hdpi)
PRODUCT_CHARACTERISTICS := tablet,nosdcard
PRODUCT_AAPT_CONFIG := normal large mdpi hdpi tvdpi xhdpi
PRODUCT_AAPT_PREF_CONFIG := hdpi

# Default Dalvik & tablet heap config
$(call inherit-product, frameworks/native/build/tablet-7in-hdpi-1024-dalvik-heap.mk)

# Pull extracted proprietary RK3188/RK616 blobs if present
$(call inherit-product-if-exists, vendor/jpay/jp5s/jp5s-vendor.mk)
