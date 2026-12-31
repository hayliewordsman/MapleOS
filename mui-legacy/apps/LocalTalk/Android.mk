LOCAL_PATH := $(call my-dir)

# Builds localtalk v0.5 directly from source (with mapl share branding
# and zero Holo styles).
include $(CLEAR_VARS)
LOCAL_PACKAGE_NAME := LocalTalk
LOCAL_SRC_FILES := $(call all-java-files-under, src)
LOCAL_RESOURCE_DIR := $(LOCAL_PATH)/res
LOCAL_ASSET_DIR := $(LOCAL_PATH)/assets
LOCAL_CERTIFICATE := platform
LOCAL_SDK_VERSION := 17
include $(BUILD_PACKAGE)
