# Product definition for mUI legacy 0.1 on JPay JP5S
$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base.mk)
$(call inherit-product, device/jpay/jp5s/device.mk)
$(call inherit-product, vendor/mapl/config/mui_legacy.mk)

PRODUCT_NAME := mui_jp5s
PRODUCT_DEVICE := jp5s
PRODUCT_BRAND := mapl
PRODUCT_MODEL := mUI legacy (JP5S)
PRODUCT_MANUFACTURER := JPay

PRODUCT_BUILD_PROP_OVERRIDES += \
    PRODUCT_NAME=jp5s \
    BUILD_FINGERPRINT="mapl/mui_jp5s/jp5s:4.2.2/JDQ39E/mui.legacy.0.1:userdebug/test-keys" \
    PRIVATE_BUILD_DESC="mui_jp5s-userdebug 4.2.2 JDQ39E mui.legacy.0.1 test-keys"
