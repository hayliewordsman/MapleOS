LOCAL_PATH := $(call my-dir)
include $(CLEAR_VARS)
LOCAL_PACKAGE_NAME := MaplOfficeImpress
LOCAL_CERTIFICATE := platform
LOCAL_SRC_FILES := $(call all-java-files-under, src)
LOCAL_STATIC_JAVA_LIBRARIES := MaplUI
LOCAL_PROGUARD_ENABLED := disabled
include $(BUILD_PACKAGE)
