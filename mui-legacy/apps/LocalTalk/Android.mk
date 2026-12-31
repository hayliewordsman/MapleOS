LOCAL_PATH := $(call my-dir)

# Prebuilt integration for `localtalk` (lowercase branding).
# Bundle Codex's latest release APK using:
#   ./mui-legacy/tools/bundle_localtalk.sh /path/to/localtalk-release.apk

ifneq ($(wildcard $(LOCAL_PATH)/prebuilt/localtalk.apk),)
include $(CLEAR_VARS)
LOCAL_MODULE := LocalTalk
LOCAL_SRC_FILES := prebuilt/localtalk.apk
LOCAL_MODULE_CLASS := APPS
LOCAL_MODULE_SUFFIX := $(COMMON_ANDROID_PACKAGE_SUFFIX)
LOCAL_CERTIFICATE := PRESIGNED
include $(BUILD_PREBUILT)
endif
