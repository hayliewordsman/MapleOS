# CM 10.1 (Android 4.2.2) Framework Patches for mUI legacy 0.1

These four minimal, isolated patches are applied on top of LineageOS/CyanogenMod
`cm-10.1` (`frameworks/base`) when building the full ROM image:

1. **`0001-bootanimation-dark-mapl-clearcolor.patch`**
   - File: `frameworks/base/cmds/bootanimation/BootAnimation.cpp`
   - Changes the OpenGL `glClearColor` from pure black `(0, 0, 0, 1)` to dark-mapl
     `#30201c` (`48/255.0f, 32/255.0f, 28/255.0f, 1.0f`) so landscape sidebars
     around the 800×1280 portrait-primary boot animation blend seamlessly edge-to-edge.

2. **`0002-framework-mapl-light-dark-toggle.patch`**
   - Files: `frameworks/base/core/java/android/app/ActivityThread.java`,
     `frameworks/base/core/java/android/content/res/Configuration.java`
   - Reads `persist.sys.mapl.theme` (`light` default, or `dark`) and
     `Settings.System.getString(cr, "mapl_theme_mode")`, listens for
     `org.maplos.mui.ACTION_THEME_CHANGED`, and automatically switches
     `Theme.DeviceDefault` / `Theme.Mapl` between `Theme.Mapl.Light` and
     `Theme.Mapl.Dark` systemwide without rebooting.

3. **`0003-keyguard-boot-multiuser-selector.patch`**
   - Files: `frameworks/base/policy/src/com/android/internal/policy/impl/keyguard/KeyguardHostView.java`,
     `KeyguardMultiUserSelectorView.java`
   - Shows the multi-user selector immediately on boot when
     `persist.sys.mapl.boot_user_picker=true` (even if only 1 user exists yet,
     offering an inline "+ Add user" / "Guest" affordance and styled in Light/Dark
     maple with Fraunces clock + DM Sans user chips instead of Holo).

4. **`0004-systemui-mapl-quicksettings-tiles.patch`**
   - Files: `frameworks/base/packages/SystemUI/src/com/android/systemui/statusbar/phone/QuickSettings.java`
   - Registers two first-class Quick Settings tiles:
     - `mapl_theme`: Toggles Light maple / Dark maple systemwide (`persist.sys.mapl.theme`
       + `Settings.System.putString("mapl_theme_mode", ...)` + broadcasts
       `org.maplos.mui.ACTION_THEME_CHANGED`).
     - `mapl_share`: Launches / toggles `org.maplos.share` (`mapl share`) Wi-Fi Direct
       sharing directly from Quick Settings.
   - Ensures the native Android 4.2.2 `user` tile is always enabled on tablets for
     instant multi-user switching from Quick Settings.
