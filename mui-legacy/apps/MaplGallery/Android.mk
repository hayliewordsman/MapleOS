LOCAL_PATH := $(call my-dir)
include $(CLEAR_VARS)
LOCAL_PACKAGE_NAME := MaplGallery
LOCAL_OVERRIDES_PACKAGES := Gallery2 Gallery
LOCAL_SRC_FILES := $(call all-java-files-under, src)
LOCAL_STATIC_JAVA_LIBRARIES := MaplUI
LOCAL_CERTIFICATE := platform
LOCAL_SDK_VERSION := 17
include $(BUILD_PACKAGE)
