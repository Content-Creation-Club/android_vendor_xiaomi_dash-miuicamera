#!/usr/bin/env python3

"""Prepare dash OS4.0.4 camera prebuilts from the existing APK work tree."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile

import slow_motion

ROOT = Path(__file__).absolute().parents[4]
REPOSITORY = Path(__file__).resolve().parents[1]
DEST = REPOSITORY / "prebuilts"
INPUTS = REPOSITORY / "inputs"
PATCHELF = ROOT / "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
UNUSED_GRAPHICS = "android.hardware.graphics.common-V7-ndk.so"
PANORAMA_SPLIT = INPUTS / "panorama.apk"
PANORAMA_MD5 = "3891f5ead83911e32d24b14c7ba7554b"
PANORAMA_FUSED_MODULE = (
    '        <meta-data android:name="shadow.bundletool.com.android.dynamic.apk.fused.modules" '
    'android:value="panorama"/>\n'
)
CAMERA_COUNTDOWN_PERMISSION = (
    '    <uses-permission android:name="me.sandai.dashled.permission.CAMERA_COUNTDOWN"/>\n'
)
LIBRARIES = (
    "libcamera_algoup_jni.xiaomi.so",
    "libcamera_mianode_jni.xiaomi.so",
    "libcamera_ispinterface_jni.xiaomi.so",
    "libmtkisp_metadata_sys.so",
    "vendor.mediatek.hardware.camera.isphal@1.0.so",
    "vendor.mediatek.hardware.camera.isphal-V1-ndk.so",
)

# OS4.0.4 stock resource table paths; apktool gives these resources full names.
# ResourceLoader opens assets/obfu_res/<resource table path>, not res/ directly.
ENCRYPTED_DRAWABLES = {
    '_Ty.webp': 'drawable/cv_type_popup_classic.webp',
    'mDB.webp': 'drawable/cv_type_popup_default.webp',
    'KaK.webp': 'drawable/cv_type_popup_natural.webp',
    'T-X.webp': 'drawable/desc_id_photo_first.webp',
    '1-g.webp': 'drawable/desc_id_photo_second.webp',
    'ujn.webp': 'drawable/desc_id_photo_three.webp',
    'xco.xml': 'drawable/find_best_photos_arrow.xml',
    'Fzf.xml': 'drawable/find_best_photos_icon.xml',
    'I3f.xml': 'drawable/ic_ai_posture_guide.xml',
    '2zC.xml': 'drawable/ic_ai_posture_guide_on.xml',
    'qmT.xml': 'drawable/ic_ai_smart_composition.xml',
    'z6_.xml': 'drawable/ic_ai_smart_composition_on.xml',
    'pkq.xml': 'drawable/ic_ai_smart_creation_tip.xml',
    'mn4.xml': 'drawable/ic_ai_smart_creation_tip_new.xml',
    'S-f.xml': 'drawable/ic_ai_smart_creation_tip_non_blur.xml',
    'rrc.xml': 'drawable/ic_ai_smart_recommend.xml',
    '7hu.xml': 'drawable/ic_ai_smart_recommend_on.xml',
    'XDp.xml': 'drawable/ic_config_dual_video_merge.xml',
    '_S3.xml': 'drawable/ic_config_dual_video_standalone.xml',
    'b3I.xml': 'drawable/ic_config_portrait_center_off.xml',
    '4fk.xml': 'drawable/ic_cv_logo.xml',
    'r4s.xml': 'drawable/ic_cvtype_item_1_mm.xml',
    'kcg.xml': 'drawable/ic_cvtype_item_1_top_mm.xml',
    '4cg.xml': 'drawable/ic_cvtype_item_2_mm.xml',
    'u2T.xml': 'drawable/ic_cvtype_item_2_top_mm.xml',
    'Dmq1.xml': 'drawable/ic_cvtype_item_classic.xml',
    '1jW.xml': 'drawable/ic_cvtype_item_classic_cn.xml',
    'zZz.xml': 'drawable/ic_cvtype_item_classic_tc.xml',
    '3gC.xml': 'drawable/ic_cvtype_item_classic_top_menu.xml',
    'nYt.xml': 'drawable/ic_cvtype_item_classic_top_menu_cn.xml',
    '1Fb.xml': 'drawable/ic_cvtype_item_classic_top_menu_halo.xml',
    'XbB.xml': 'drawable/ic_cvtype_item_classic_top_menu_halo_cn.xml',
    'ItB.xml': 'drawable/ic_cvtype_item_classic_top_menu_halo_tc.xml',
    'wjA.xml': 'drawable/ic_cvtype_item_classic_top_menu_tc.xml',
    '4et.xml': 'drawable/ic_cvtype_item_default.xml',
    '-WG.xml': 'drawable/ic_cvtype_item_default_cn.xml',
    'fwz.xml': 'drawable/ic_cvtype_item_default_tc.xml',
    'nSC.xml': 'drawable/ic_cvtype_item_default_top_menu.xml',
    'Kgd.xml': 'drawable/ic_cvtype_item_default_top_menu_cn.xml',
    '6Ss.xml': 'drawable/ic_cvtype_item_default_top_menu_halo.xml',
    '4EY.xml': 'drawable/ic_cvtype_item_default_top_menu_halo_cn.xml',
    '66e.xml': 'drawable/ic_cvtype_item_default_top_menu_halo_tc.xml',
    '8lX.xml': 'drawable/ic_cvtype_item_default_top_menu_tc.xml',
    '2Pc.xml': 'drawable/ic_cvtype_item_master.xml',
    'RAu.xml': 'drawable/ic_cvtype_item_master_top_menu.xml',
    'FRQ.xml': 'drawable/ic_cvtype_item_master_top_menu_v2.xml',
    'XU_.xml': 'drawable/ic_cvtype_item_master_top_menu_v2_cn.xml',
    'r1D.xml': 'drawable/ic_cvtype_item_master_top_menu_v2_tc.xml',
    'QIh.xml': 'drawable/ic_cvtype_item_master_v2.xml',
    'PzF.xml': 'drawable/ic_cvtype_item_master_v2_cn.xml',
    'mUy.xml': 'drawable/ic_cvtype_item_master_v2_tc.xml',
    'eWs.xml': 'drawable/ic_cvtype_item_natural.xml',
    'AKi.xml': 'drawable/ic_cvtype_item_natural_cn.xml',
    'SXo.xml': 'drawable/ic_cvtype_item_natural_portrait.xml',
    'cE4.xml': 'drawable/ic_cvtype_item_natural_portrait_cn.xml',
    'kxu.xml': 'drawable/ic_cvtype_item_natural_portrait_top_menu.xml',
    'uYE.xml': 'drawable/ic_cvtype_item_natural_portrait_top_menu_cn.xml',
    'GX7.xml': 'drawable/ic_cvtype_item_natural_top_menu.xml',
    'gTr.xml': 'drawable/ic_cvtype_item_natural_top_menu_cn.xml',
    's2c.xml': 'drawable/ic_cvtype_item_natural_top_menu_halo.xml',
    '11f.xml': 'drawable/ic_cvtype_item_natural_top_menu_halo_cn.xml',
    'U7A.xml': 'drawable/ic_cvtype_item_other.xml',
    'jd0.xml': 'drawable/ic_cvtype_item_other_top_menu.xml',
    'V9y.xml': 'drawable/ic_cvtype_item_other_top_menu_v2.xml',
    'pPQ.xml': 'drawable/ic_cvtype_item_other_top_menu_v2_cn.xml',
    'Yci.xml': 'drawable/ic_cvtype_item_other_top_menu_v2_tc.xml',
    'vA1.xml': 'drawable/ic_cvtype_item_other_v2.xml',
    'B63.xml': 'drawable/ic_cvtype_item_other_v2_cn.xml',
    'uR3.xml': 'drawable/ic_cvtype_item_other_v2_tc.xml',
    'QbO.xml': 'drawable/ic_cvtype_item_street_1.xml',
    'UL8.xml': 'drawable/ic_cvtype_item_street_1_cn.xml',
    '3mG.xml': 'drawable/ic_cvtype_item_street_2.xml',
    'ZoM.xml': 'drawable/ic_cvtype_item_street_2_cn.xml',
    'Ce6.xml': 'drawable/ic_function_close_group_photo.xml',
    '-nF.xml': 'drawable/ic_function_open_group_photo.xml',
    'PPl.xml': 'drawable/ic_long_press_video_lock.xml',
    'zZQ.xml': 'drawable/ic_menu_picture_pixel_auto.xml',
    '5kO.xml': 'drawable/ic_mode_dual_video_new.xml',
    'pDa.xml': 'drawable/ic_mode_id_photo.xml',
    'tz2.xml': 'drawable/ic_mode_underwater.xml',
    'Mr5.xml': 'drawable/ic_top_bar_picture_pixel_auto.xml',
    'T86.xml': 'drawable/ic_top_config_pro_mode_bt2020_off.xml',
    'JPW.xml': 'drawable/ic_top_config_pro_mode_bt2020_on.xml',
    'i-T.xml': 'drawable/ic_vector_group_photo_off.xml',
    '_0X.xml': 'drawable/ic_vector_group_photo_on.xml',
    '5c2.xml': 'drawable/ic_vector_menu_group_photo_off.xml',
    '52C.xml': 'drawable/ic_vector_menu_group_photo_on.xml',
    '9cp.webp': 'drawable/ic_west_coast_princess.webp',
    'Gu2.webp': 'drawable/ic_west_coast_queen.webp',
    'itf.xml': 'drawable/id_photo_custom_size_hint.xml',
    'mGW.webp': 'drawable/newbie_guide_dialog_200m_image.webp',
    'Rkb.webp': 'drawable/newbie_guide_dialog_ai_pose_image.webp',
    '7mG.xml': 'drawable/newbie_guide_dialog_button_bg.xml',
    '7dI.webp': 'drawable/newbie_guide_dialog_idphoto_image.webp',
    'RFv.xml': 'drawable/newbie_guide_dialog_indicator_selected.xml',
    'P5w.xml': 'drawable/newbie_guide_dialog_indicator_unselected.xml',
    'L61.webp': 'drawable/newbie_guide_dialog_legendary_image.webp',
    '0uD.webp': 'drawable/newbie_guide_dialog_long_press_switch_video_image.webp',
    'mR7.webp': 'drawable/newbie_guide_dialog_original_style_image_chinese_simplified.webp',
    '-UC.webp': 'drawable/newbie_guide_dialog_original_style_image_chinese_traditional.webp',
    'e31.webp': 'drawable/newbie_guide_dialog_original_style_image_english.webp',
    '6rR.webp': 'drawable/newbie_guide_dialog_portrait_fill_light_image.webp',
    '531.webp': 'drawable/newbie_guide_dialog_underwater_image.webp',
    '1dQ.webp': 'drawable/newbie_guide_dialog_upgrade_filter_image.webp',
    '-EQ.webp': 'drawable/portrait_cv_type_popup_leica.webp',
    'PBH.webp': 'drawable/portrait_cv_type_popup_leica_cn.webp',
    '5OX.webp': 'drawable/portrait_cv_type_popup_master.webp',
    'DuT.webp': 'drawable/portrait_cv_type_popup_master_cn.webp',
    'uRe.webp': 'drawable/portrait_cv_type_popup_natural.webp',
    '9Ws.webp': 'drawable/portrait_cv_type_popup_natural_cn.webp'
}


def restore_resource_paths(decoded):
    assets = decoded / "assets/obfu_res/res"
    for original, rebuilt in ENCRYPTED_DRAWABLES.items():
        assert (decoded / "res" / rebuilt).is_file(), rebuilt
        (assets / rebuilt).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(assets / original, assets / rebuilt)


def embed_panorama(decoded):
    """Fuse the stock Panorama payload into the base APK instead of Qigsaw."""
    assert hashlib.md5(PANORAMA_SPLIT.read_bytes()).hexdigest() == PANORAMA_MD5
    with zipfile.ZipFile(PANORAMA_SPLIT) as split:
        for name in split.namelist():
            if name.startswith("lib/arm64-v8a/") or name in (
                "assets/beauty_ui9_intelligent_params.config",
                "assets/eyelineblush.cng",
            ):
                target = decoded / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(split.read(name))

    manifest = decoded / "AndroidManifest.xml"
    text = manifest.read_text()
    if PANORAMA_FUSED_MODULE not in text:
        marker = "        <meta-data android:name=\"miui.rear.policy\""
        assert text.count(marker) == 1
        text = text.replace(marker, PANORAMA_FUSED_MODULE + marker)
        manifest.write_text(text)

    split_info = decoded / "assets/qigsaw_5.0.0.0_2.0.json"
    info = json.loads(split_info.read_text())
    info["updateSplits"] = [name for name in info["updateSplits"] if name != "panorama"]
    split_info.write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")


def add_camera_countdown_permission(decoded):
    manifest = decoded / "AndroidManifest.xml"
    text = manifest.read_text()
    if CAMERA_COUNTDOWN_PERMISSION not in text:
        marker = '    <original-package android:name="com.android.camera"/>\n'
        assert text.count(marker) == 1
        manifest.write_text(text.replace(marker, marker + CAMERA_COUNTDOWN_PERMISSION))

# Keep the existing class-presence probe, but do not force Xiaomi audio on MTK.
AUDIO_PATCHES = []
for register, present, absent in (("v4", 1, 2), ("v1", 4, 5)):
    old = f"""    if-nez {register}, :cond_{present}

    invoke-static {{}}, Lm7/a;->f()Z

    move-result {register}

    if-eqz {register}, :cond_{absent}
"""
    new = f"    if-eqz {register}, :cond_{absent}\n"
    AUDIO_PATCHES.append((old, new))
LISTENER_OLD = """    new-instance v0, Lsq/i$a;

    invoke-direct {v0, p0}, Lsq/i$a;-><init>(Lsq/i;)V
"""
LISTENER_NEW = """    const/4 v0, 0x0
"""
# Static vendor capabilities are not capture-request keys, even outside MIUI.
VENDOR_KEYS_OLD = """    invoke-static {}, LFe/c;->n()Z

    move-result p2

    if-eqz p2, :cond_1

    sget-object p2, Ldq/a;->a:"""
VENDOR_KEYS_NEW = """    const/4 p2, 0x1

    if-eqz p2, :cond_1

    sget-object p2, Ldq/a;->a:"""
# Xiaomi Camera implements this HDR mode as an HEVC session. Keep the stored
# controls aligned with the effective encoder instead of showing H.264 while
# the recorder silently selects HEVC.
VIDEO_ENCODER_HDR_OLD = """:cond_0
    instance-of v1, p2, Ljava/lang/String;
"""
VIDEO_ENCODER_HDR_NEW = """:cond_0
    const-string v1, "pref_video_encoder_key"

    invoke-virtual {v1, p1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_dash_video_encoder

    const-string v1, "h265"

    invoke-virtual {v1, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :cond_dash_video_encoder

    invoke-static {}, Lh2/a;->a()Ls2/n1;

    move-result-object v1

    const-class v3, Lt2/a;

    invoke-virtual {v1, v3}, Lii/b;->x(Ljava/lang/Class;)Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Lt2/a;

    const/4 v4, 0x0

    invoke-virtual {v1, v4}, Lt2/a;->y(Z)V

    invoke-virtual {p0}, Lcom/android/camera/fragment/settings/b;->getContraryConfig()Ls2/n1;

    move-result-object v1

    invoke-virtual {v1, v3}, Lii/b;->x(Ljava/lang/Class;)Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Lt2/a;

    invoke-virtual {v1, v4}, Lt2/a;->y(Z)V

    :cond_dash_video_encoder
    instance-of v1, p2, Ljava/lang/String;
"""
HDR_ENCODER_UI_OLD = """    if-eqz p1, :cond_b

    invoke-direct {p0, v3}, Lcom/android/camera/fragment/settings/CameraCamcorderPreferenceFragment;->updateVideoModeSetting(Ljava/lang/String;)V

    invoke-direct {p0}, Lcom/android/camera/fragment/settings/CameraCamcorderPreferenceFragment;->dealHDR10Mutex()V
"""
HDR_ENCODER_UI_NEW = """    if-eqz p1, :cond_b

    invoke-direct {p0, v3}, Lcom/android/camera/fragment/settings/CameraCamcorderPreferenceFragment;->updateVideoModeSetting(Ljava/lang/String;)V

    const-string p1, "h265"

    const-string v4, "pref_video_encoder_key"

    invoke-virtual {p0, v4, p1}, Lcom/android/camera/fragment/settings/b;->updateSharePreference(Ljava/lang/String;Ljava/lang/Object;)V

    iget-object p1, p0, Lcom/android/camera/fragment/settings/b;->mPreferenceGroup:Landroidx/preference/PreferenceScreen;

    invoke-virtual {p1, v4}, Landroidx/preference/PreferenceGroup;->k0(Ljava/lang/CharSequence;)Landroidx/preference/Preference;

    move-result-object p1

    instance-of v4, p1, Lcom/android/camera/ui/ValuePreference;

    if-eqz v4, :cond_dash_hdr_encoder_ui

    check-cast p1, Lcom/android/camera/ui/ValuePreference;

    invoke-virtual {p0, p1}, Lcom/android/camera/fragment/settings/CameraCamcorderPreferenceFragment;->updateValuePreference(Lcom/android/camera/ui/ValuePreference;)V

    :cond_dash_hdr_encoder_ui
    invoke-direct {p0}, Lcom/android/camera/fragment/settings/CameraCamcorderPreferenceFragment;->dealHDR10Mutex()V
"""
# Route Xiaomi Camera's stock color-strip countdown callback to DashLED. The
# explicit receiver is protected by a signature permission in DashLedService.
COLOR_LIGHT_BRIDGE_OLD = """.method public static a(Landroid/content/Context;)V
    .locals 14

    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;
"""
COLOR_LIGHT_BRIDGE_NEW = """.method public static a(Landroid/content/Context;)V
    .locals 14

    const-string v0, "me.sandai.dashled.permission.CAMERA_COUNTDOWN"

    invoke-virtual {p0, v0}, Landroid/content/Context;->checkSelfPermission(Ljava/lang/String;)I

    move-result v0

    if-eqz v0, :dash_led_available

    return-void

    :dash_led_available
    new-instance v0, Landroid/content/Intent;

    const-string v1, "me.sandai.dashled.action.CAMERA_COUNTDOWN_TICK"

    invoke-direct {v0, v1}, Landroid/content/Intent;-><init>(Ljava/lang/String;)V

    const-string v1, "me.sandai.dashled"

    const-string v2, "me.sandai.dashled.CameraCountdownReceiver"

    invoke-virtual {v0, v1, v2}, Landroid/content/Intent;->setClassName(Ljava/lang/String;Ljava/lang/String;)Landroid/content/Intent;

    const-string v1, "duration_ms"

    const/16 v2, 0x12c

    invoke-virtual {v0, v1, v2}, Landroid/content/Intent;->putExtra(Ljava/lang/String;I)Landroid/content/Intent;

    invoke-virtual {p0, v0}, Landroid/content/Context;->sendBroadcast(Landroid/content/Intent;)V

    return-void

    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;
"""
def patch(path, old, new, count):
    text = path.read_text()
    if old in text:
        if text.count(old) != count:
            raise ValueError(f"Unexpected APK revision: {path}")
        path.write_text(text.replace(old, new))
    else:
        assert text.count(new) >= count, f"Patch does not match: {path}"


# Keep internal reset state at zero; clear only the display override.
BRIGHTNESS_RESETS = (
    ("smali/F1/K2.smali", "v1, v0", "v0"),
    ("smali/u6/v.smali", "v3, p0", "p0"),
    ("smali/F1/Y2.smali", "v0, v5", "v5"),
)


def brightness_reset_code(registers, value):
    call = f"    invoke-virtual {{{registers}}}, Landroid/hardware/display/DisplayManager;->setTemporaryAutoBrightnessAdjustment(F)V"
    return call, f"    const/high16 {value}, 0x7fc00000    # Float.NaN\n\n" + call


def patch_brightness_reset(decoded):
    for name, registers, value in BRIGHTNESS_RESETS:
        old, new = brightness_reset_code(registers, value)
        if new not in (decoded / name).read_text():
            patch(decoded / name, old, new, 1)


def check(decoded):
    slow_motion.check(decoded)
    for name, registers, value in BRIGHTNESS_RESETS:
        assert (decoded / name).read_text().count(brightness_reset_code(registers, value)[1]) == 1
    for name in ("smali/F1/K2.smali", "smali/u6/v.smali"):
        assert "0x3f000000    # 0.5f" in (decoded / name).read_text()
    assets = decoded / "assets/obfu_res/res"
    for original, rebuilt in ENCRYPTED_DRAWABLES.items():
        assert (assets / original).read_bytes() == (assets / rebuilt).read_bytes()
    audio = (decoded / "smali/com/android/camera/module/video/AiAudioController.smali").read_text()
    listener = (decoded / "smali_classes11/sq/i.smali").read_text()
    capabilities = (decoded / "smali_classes4/n9/f.smali").read_text()
    preferences = (decoded / "smali/com/android/camera/fragment/settings/b.smali").read_text()
    video_preferences = (decoded / "smali/com/android/camera/fragment/settings/CameraCamcorderPreferenceFragment.smali").read_text()
    color_light = (decoded / "smali_classes11/gq/a.smali").read_text()
    assert VENDOR_KEYS_OLD not in capabilities
    assert capabilities.count(VENDOR_KEYS_NEW) == 1
    assert VIDEO_ENCODER_HDR_OLD not in preferences
    assert preferences.count(VIDEO_ENCODER_HDR_NEW) == 1
    assert HDR_ENCODER_UI_OLD not in video_preferences
    assert video_preferences.count(HDR_ENCODER_UI_NEW) == 1
    assert COLOR_LIGHT_BRIDGE_OLD not in color_light
    assert color_light.count(COLOR_LIGHT_BRIDGE_NEW) == 1
    for old, new in AUDIO_PATCHES:
        assert old not in audio
        assert audio.count(new) == 1
    for register, (_, new) in zip(("v4", "v1"), AUDIO_PATCHES):
        probe = f"invoke-static {{}}, LI1/a;->b()Z\n\n    move-result {register}\n\n{new}"
        assert audio.count(probe) == 1
    assert LISTENER_OLD not in listener
    assert "const/4 v0, 0x0\n\n    iput-object v0, p0, Lsq/i;->r:" in listener
    native = (DEST / "lib64/libcamera_algoup_jni.xiaomi.so").read_bytes()
    assert native[0x4210:0x4214] == bytes.fromhex("08 a9 40 f9")
    for name in LIBRARIES:
        assert (DEST / "lib64" / name).is_file()
    assert hashlib.md5(PANORAMA_SPLIT.read_bytes()).hexdigest() == PANORAMA_MD5
    manifest = (decoded / "AndroidManifest.xml").read_text()
    assert manifest.count(PANORAMA_FUSED_MODULE) == 1
    assert manifest.count(CAMERA_COUNTDOWN_PERMISSION) == 1
    info = json.loads((decoded / "assets/qigsaw_5.0.0.0_2.0.json").read_text())
    assert "panorama" not in info["updateSplits"]
    with zipfile.ZipFile(PANORAMA_SPLIT) as split:
        for name in split.namelist():
            if name.startswith("lib/arm64-v8a/") or name in (
                "assets/beauty_ui9_intelligent_params.config",
                "assets/eyelineblush.cng",
            ):
                assert (decoded / name).read_bytes() == split.read(name)
    isp = DEST / "lib64/vendor.mediatek.hardware.camera.isphal-V1-ndk.so"
    needed = subprocess.check_output([str(PATCHELF), "--print-needed", str(isp)], text=True)
    assert UNUSED_GRAPHICS not in needed
    print("Camera patch checks passed (6.7.000480.0).")


def main():
    global PATCHELF
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded", type=Path)
    parser.add_argument("stock_system_ext", type=Path, nargs="?")
    parser.add_argument("--patchelf", type=Path, default=PATCHELF)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--restore-resource-paths", action="store_true")
    parser.add_argument("--patch-brightness-reset", action="store_true")
    args = parser.parse_args()
    PATCHELF = args.patchelf
    if args.patch_brightness_reset:
        patch_brightness_reset(args.decoded)
        check(args.decoded)
        return
    if args.restore_resource_paths:
        restore_resource_paths(args.decoded)
        check(args.decoded)
        return
    if args.check:
        check(args.decoded)
        return
    for old, new in AUDIO_PATCHES:
        patch(args.decoded / "smali/com/android/camera/module/video/AiAudioController.smali", old, new, 1)
    patch(args.decoded / "smali_classes11/sq/i.smali", LISTENER_OLD, LISTENER_NEW, 1)
    patch(args.decoded / "smali_classes4/n9/f.smali", VENDOR_KEYS_OLD, VENDOR_KEYS_NEW, 1)
    patch(args.decoded / "smali/com/android/camera/fragment/settings/b.smali", VIDEO_ENCODER_HDR_OLD, VIDEO_ENCODER_HDR_NEW, 1)
    patch(args.decoded / "smali/com/android/camera/fragment/settings/CameraCamcorderPreferenceFragment.smali", HDR_ENCODER_UI_OLD, HDR_ENCODER_UI_NEW, 1)
    patch(args.decoded / "smali_classes11/gq/a.smali", COLOR_LIGHT_BRIDGE_OLD, COLOR_LIGHT_BRIDGE_NEW, 1)
    add_camera_countdown_permission(args.decoded)
    restore_resource_paths(args.decoded)
    patch_brightness_reset(args.decoded)
    slow_motion.apply(args.decoded)
    embed_panorama(args.decoded)
    if args.stock_system_ext is not None:
        (DEST / "lib64").mkdir(parents=True, exist_ok=True)
        for name in LIBRARIES:
            source = args.stock_system_ext / "lib64" / name
            target = DEST / "lib64" / name
            if name == "libcamera_algoup_jni.xiaomi.so":
                data = source.read_bytes()
                # Local libgui vtable: +0x150 is connect, +0x158 is detachNextBuffer.
                assert data[0x4210:0x4214] == bytes.fromhex("08 ad 40 f9")
                target.write_bytes(
                    data[:0x4210] + bytes.fromhex("08 a9 40 f9") + data[0x4214:]
                )
            else:
                shutil.copyfile(source, target)
            if name == "vendor.mediatek.hardware.camera.isphal-V1-ndk.so":
                symbols = subprocess.check_output(
                    ["readelf", "--dyn-syms", "--wide", str(target)], text=True
                )
                assert not any(
                    " UND " in line and "8graphics" in line
                    for line in symbols.splitlines()
                )
                # This blob only uses graphics enums; there are no graphics symbol imports.
                subprocess.run(
                    [str(PATCHELF), "--remove-needed", UNUSED_GRAPHICS, str(target)],
                    check=True,
                )
    check(args.decoded)
    subprocess.run(["apktool", "b", str(args.decoded), "-o", str(DEST / "MiuiCamera.apk")], check=True)


if __name__ == "__main__":
    main()
