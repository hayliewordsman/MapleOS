# mapl compute · hardware target

The first ARM64 desktop target is the **Orange Pi 5 Max** from Shenzhen
Xunlong, with **8 GB LPDDR5**, **256 GB storage** and a custom-branded
acrylic case. The case and capacity describe the planned product. The
board has not yet passed a physical maplOS boot or thermal test.

[Orange Pi's specifications](http://www.orangepi.org/html/hardWare/computerAndMicrocontrollers/details/Orange-Pi-5-Max.html)
list the Rockchip RK3588 with four Cortex-A76 and four Cortex-A55 cores,
Mali-G610 graphics, an 8 GB memory option and USB-C power at 5 V / 5 A.
The board supports socketed or factory-fitted eMMC up to 256 GB, depending
on assembly, and an M.2 M-key PCIe 3.0 ×4 NVMe drive. Confirm the actual
medium, module part number and boot order with Xunlong before freezing
an installer target. A capacity alone cannot identify a disk.

The [upstream Linux device tree](https://github.com/torvalds/linux/blob/master/arch/arm64/boot/dts/rockchip/rk3588-orangepi-5-max.dts)
identifies the board as `xunlong,orangepi-5-max` and `rockchip,rk3588`.
The session checks both identifiers to select the desktop on a touch
monitor and to show the board in Settings → About. A generic RK3588 or a
different Orange Pi keeps normal detection. A manual tablet override
still takes precedence.

## First unit checklist

1. Record the PCB revision, installed flash, power supply, firmware,
   bootloader, recovery method and device tree from a known-good image.
   Keep a working recovery card and a serial console available.
2. Check the running board with these read-only commands.

   ```sh
   uname -m
   tr '\000' '\n' </sys/firmware/devicetree/base/compatible
   grep MemTotal /proc/meminfo
   lsblk -o NAME,TYPE,TRAN,SIZE,MODEL,MOUNTPOINTS
   findmnt /
   ```

3. Boot removable media first. Verify RK3588 firmware, DTB, kernel, GPU
   acceleration under Sway, HDMI hotplug, HiDPI, USB HID, audio, Ethernet,
   Wi-Fi and Bluetooth. A generic Fedora ARM64 VM passing is insufficient.
4. Check ventilation and cooler clearance inside the final acrylic case.
   Compare open and closed case temperatures, frequency throttling, power
   stability and storage errors under sustained CPU, GPU and disk load.
5. On a dedicated test unit, verify install and cold boot from the intended
   256 GB device, update, rollback and recovery. Record storage health and
   memory pressure under the intended app workload. Qualify Android and
   translated Windows programs independently.
