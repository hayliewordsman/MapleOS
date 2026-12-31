LOCAL_PATH := $(call my-dir)

# Replaces AOSP Browser / Chromium with Firefox/Fennec 68.11.0 ESR (Gecko 68, armeabi-v7a)
# rebranded and skinned as `mapl browser` (org.maplos.browser).
# Run ./repack_mapl_browser.sh to populate prebuilt/mapl-browser.apk before `make`.

ifneq ($(wildcard $(LOCAL_PATH)/prebuilt/mapl-browser.apk),)
include $(CLEAR_VARS)
LOCAL_MODULE := MaplBrowser
LOCAL_OVERRIDES_PACKAGES := Browser Browser2 Chromium
LOCAL_SRC_FILES := prebuilt/mapl-browser.apk
LOCAL_MODULE_CLASS := APPS
LOCAL_MODULE_SUFFIX := $(COMMON_ANDROID_PACKAGE_SUFFIX)
LOCAL_CERTIFICATE := PRESIGNED
include $(BUILD_PREBUILT)
endif
