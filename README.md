# Xiaomi Camera for Redmi Turbo 5 Max (dash)

EN | [中文](README_zh.md)

Aperture, hate it.

## Version

- Extracted from: `OS4.0.4.0.XPLCNXM`
- Vendor/odm baseline: `OS4.0.4.0.XPLCNXM`
- Inputs: 
  * MiuiCamera `6.7.000480.0` (`670004800`)
  * panorama `8.4.1@17`

## Build

Map this repository to `vendor/xiaomi/dash-miuicamera`:

```xml
<project
    path="vendor/xiaomi/dash-miuicamera"
    name="Content-Creation-Club/android_vendor_xiaomi_dash-miuicamera"
    remote="gh"
    revision="main" />
```

```sh
python3 vendor/xiaomi/dash-miuicamera/tools/fetch-inputs.py --firmware /path/to/OS4-firmware
python3 vendor/xiaomi/dash-miuicamera/tools/build.py
```

The script extracts Camera from OS4 `product.img` and six libraries from
`system_ext.img`. Panorama remains the stock `8.4.1@17` split. Inputs are
verified before the libraries are patched into `prebuilts/lib64`.

The device product may include the integration conditionally:

```make
$(call inherit-product-if-exists, vendor/xiaomi/dash-miuicamera/miuicamera.mk)
```

After manually patching, you should sign it yourself.

Platform signature is used automatically when built as part of your ROM.

## Credits

[xiaomi-dash-dev](https://github.com/xiaomi-dash-dev/android_device_xiaomi_dash-miuicamera)

[xiaomi-onyx-dev](https://github.com/xiaomi-onyx-dev/android_device_xiaomi_onyx-miuicamera)

This port builds on the `onyx` camera integration and `dash` port, adapting selected configuration and blob fixes. 

Python build and patch tooling is adapted to the OS4 6.7 camera revision.

## Ported changes

OS4 capture and Gallery editing need device verification.

- [x] MTK ISP dependency closure
- [x] Obfuscated resource restoration
- [x] HDR encoder state correction
- [x] 50MP private-stream privilege
- [x] Panorama fusion
- [x] 120/240 FPS timeline correction; 960 FPS encoder chroma-order correction
- [x] Brightness fix (affecting my device tree builds)
- [x] [DashLED](https://github.com/YorokobiMaster/android_device_xiaomi_dash/tree/lineage-23.2/dashled) countdown bridge support

## License

The WTFPL applies only to original scripts and code authored specifically for this repository.

It does not apply to Xiaomi proprietary applications, libraries, firmware, resources, or other third-party material. Such components remain subject to their respective copyright and licensing terms.

## Disclaimer

This is an unofficial community project and is not affiliated with, endorsed by, or supported by Xiaomi or LineageOS.

Don't be a dick. Fuck around and find out.
