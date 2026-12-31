# mui_legacy.mk — Product configuration for mUI legacy 0.1 (Android 4.2.2 / CM 10.1)
# Copies MapleOS mobile UI design (colours, fonts, casing, Canadian English)
# with Light maple as systemwide default + instant Light/Dark toggle.

MAPL_VENDOR := vendor/mapl

# Version & identity properties
PRODUCT_PROPERTY_OVERRIDES += \
    ro.mui.version=0.3 \
    ro.mui.codename=legacy \
    ro.mui.display.version="mUI legacy 0.3" \
    persist.sys.mapl.theme=light \
    persist.sys.mapl.boot_user_picker=true \
    ro.product.locale.language=en \
    ro.product.locale.region=CA

# Product overlays: eradicating Android Holo, enforcing Canadian English & Light maple default
PRODUCT_PACKAGE_OVERLAYS += \
    $(MAPL_VENDOR)/overlay

# Built-in mUI legacy app suite (replaces ALL stock Holo apps; NO Phone or SMS)
PRODUCT_PACKAGES += \
    MaplLauncher \
    MaplSettings \
    MaplBrowser \
    MaplNotes \
    MaplOfficeWriter \
    MaplOfficeCalc \
    MaplOfficeImpress \
    MaplMusic \
    MaplPodcasts \
    MaplFiles \
    MaplTerminal \
    MaplMail \
    MaplShare \
    MaplVnc \
    MaplClock \
    MaplCalculator \
    MaplGallery \
    MaplKeyboard \
    LocalTalk

# Static API-17 DM Sans & Fraunces fonts replacing Roboto & DroidSerif systemwide
PRODUCT_COPY_FILES += \
    $(MAPL_VENDOR)/fonts/DMSans-Regular.ttf:system/fonts/DMSans-Regular.ttf \
    $(MAPL_VENDOR)/fonts/DMSans-Medium.ttf:system/fonts/DMSans-Medium.ttf \
    $(MAPL_VENDOR)/fonts/DMSans-SemiBold.ttf:system/fonts/DMSans-SemiBold.ttf \
    $(MAPL_VENDOR)/fonts/DMSans-Bold.ttf:system/fonts/DMSans-Bold.ttf \
    $(MAPL_VENDOR)/fonts/Fraunces-Regular.ttf:system/fonts/Fraunces-Regular.ttf \
    $(MAPL_VENDOR)/fonts/Fraunces-Medium.ttf:system/fonts/Fraunces-Medium.ttf \
    $(MAPL_VENDOR)/fonts/Fraunces-SemiBold.ttf:system/fonts/Fraunces-SemiBold.ttf \
    $(MAPL_VENDOR)/fonts/Fraunces-Bold.ttf:system/fonts/Fraunces-Bold.ttf \
    $(MAPL_VENDOR)/fonts/system_fonts.xml:system/etc/system_fonts.xml \
    $(MAPL_VENDOR)/fonts/fallback_fonts.xml:system/etc/fallback_fonts.xml

# Boot animation (portrait-primary 800x1280, landscape-safe 1024x600/1280x800)
PRODUCT_COPY_FILES += \
    $(MAPL_VENDOR)/media/bootanimation.zip:system/media/bootanimation.zip

# Default North Shore wallpaper
PRODUCT_COPY_FILES += \
    $(MAPL_VENDOR)/media/NorthShore.jpg:system/media/NorthShore.jpg
