LOCAL_PATH := $(call my-dir)

# Thunderbird-lineage mail client for Android 4.2.2 (API 17):
# Official Thunderbird for Android (8.0+) requires Android 5.0+ (API 21+).
# K-9 Mail 5.600 (maintained by the Mozilla Thunderbird team) is the final
# Thunderbird-lineage release supporting Android 4.0.3+ (API 15+).
# Run ./repack_mapl_mail.sh to populate prebuilt/mapl-mail.apk.

ifneq ($(wildcard $(LOCAL_PATH)/prebuilt/mapl-mail.apk),)
include $(CLEAR_VARS)
LOCAL_MODULE := MaplMail
LOCAL_OVERRIDES_PACKAGES := Email Exchange Exchange2
LOCAL_SRC_FILES := prebuilt/mapl-mail.apk
LOCAL_MODULE_CLASS := APPS
LOCAL_MODULE_SUFFIX := $(COMMON_ANDROID_PACKAGE_SUFFIX)
LOCAL_CERTIFICATE := PRESIGNED
include $(BUILD_PREBUILT)
endif
