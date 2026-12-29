"""Standard-library regression checks for M1.1 rectification evidence.

These are source/evidence checks only; the real UE build/smoke evidence lives
under docs/verification/m11-* and is not re-executed by this test.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "docs" / "verification"
SOURCE = ROOT / "client" / "Unreal" / "TaoistWorld" / "Source" / "TaoistWorld"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class M11MouseLookTests(unittest.TestCase):
    def test_corrected_mouse_look_direction_sensitivity_and_inversion_option_are_explicit(self):
        header = read(SOURCE / "M1" / "TaoistWorldPlayerController.h")
        cpp = read(SOURCE / "M1" / "TaoistWorldPlayerController.cpp")
        self.assertIn("static constexpr float MouseLookSensitivity = 0.45f;", header)
        self.assertIn("static constexpr float MaxLookPitchDegrees = 85.0f;", header)
        self.assertIn("UCLASS(Config=Game)", header)
        self.assertIn("bool bInvertMouseY = false;", header)
        self.assertIn("ApplyLookDelta(Value.Get<float>() * MouseLookSensitivity, 0.0f);", cpp)
        # Corrected in M1.1-R2: physical mouse up yields positive MouseY; default mapping adds positive pitch.
        self.assertNotIn("ApplyLookDelta(0.0f, -Value.Get<float>() * MouseLookSensitivity);", cpp)
        self.assertIn("const float InversionSign = bInvertMouseY ? -1.0f : 1.0f;", cpp)
        self.assertIn("const float PitchDeltaDegrees = RawMouseY * MouseLookSensitivity * InversionSign;", cpp)
        self.assertIn("ApplyLookDelta(0.0f, PitchDeltaDegrees);", cpp)
        self.assertIn("TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=%.3f bInvertMouseY=%d", cpp)
        self.assertNotIn("AddPitchInput(", cpp)
        self.assertNotIn("AddYawInput(", cpp)
        body = cpp.split("void ATaoistWorldPlayerController::ApplyLookDelta", 1)[1].split("void ATaoistWorldPlayerController::HandleLookYaw", 1)[0]
        # The clamp call must cover both directions with MaxLookPitchDegrees.
        self.assertIn("FMath::Clamp(", body)
        self.assertIn("+ PitchDeltaDegrees,", body)
        self.assertIn("-MaxLookPitchDegrees,", body)
        self.assertIn("MaxLookPitchDegrees", body)
        self.assertIn("View.Roll = 0.0f;", body)

    def test_both_smoke_logs_verify_four_mouse_directions_and_limits(self):
        markers = [
            "TAOISTWORLD_M1_LOOK_CONFIG sensitivity=0.45 max_abs_pitch=85.0 pitch_sign=-1 yaw_sign=+1",
            "TAOISTWORLD_M11_MOUSE_X raw=+40 engine_axis_scale=0.07 sensitivity=0.45 yaw_before=0.00 yaw_after=1.26 expected=+1.26 ok=1",
            "TAOISTWORLD_M11_MOUSE_X_LEFT raw=-40 yaw_before=0.00 yaw_after=-1.26 expected=-1.26 normal_fps_look_left ok=1",
            "TAOISTWORLD_M11_MOUSE_Y raw=+40 engine_axis_scale=0.07 sensitivity=0.45 pitch_before=0.00 pitch_after=-1.26 expected=-1.26 normal_fps_look_down ok=1",
            "TAOISTWORLD_M11_MOUSE_Y_UP raw=-40 pitch_before=0.00 pitch_after=1.26 expected=+1.26 normal_fps_look_up ok=1",
            "TAOISTWORLD_M11_MOUSE_Y_UPPER_CLAMP raw=-6000 pitch=85.00 limit=85 ok=1",
            "TAOISTWORLD_M11_MOUSE_Y_LOWER_CLAMP raw=+6000 pitch=-85.00 limit=85 ok=1 combined_clamp_ok=1",
            "TAOISTWORLD_M11_JUMP_RISE",
            "TAOISTWORLD_M11_JUMP_LAND",
            "TAOISTWORLD_M11_EKEY key=E focus=M1_GuideSign toast_empty=0 ok=1",
            "TAOISTWORLD_M1_SMOKE_INTERACTION ok=1 id=M1_GuideSign prompt_empty=0 toast_empty=0",
            "TAOISTWORLD_M1_SMOKE_MOVE_END",
            "TAOISTWORLD_M1_SMOKE_COLLISION",
            "TAOISTWORLD_M1_SMOKE_OK move=1 collision=1 interaction=1",
            "TAOISTWORLD_M11_SMOKE_OK move=1 collision=1 interaction=1 mouse_x=1 mouse_y=1 mouse_x_left=1 mouse_y_up=1 pitch_clamp=1 jump=1 ekey=1",
            "LogExit: Exiting.",
        ]
        for name in ("m11-ue-smoke.log", "m11-ue-smoke-gpu.log"):
            text = read(VERIFY / name)
            for marker in markers:
                self.assertIn(marker, text, name)
            self.assertNotIn("Error:", text)
            self.assertNotIn("Fatal error", text)
            self.assertNotIn("Assertion failed", text)


class M11LightingTests(unittest.TestCase):
    def test_lighting_source_has_sky_skylight_sun_fills_and_bounded_exposure(self):
        h = read(SOURCE / "World" / "TaoistWorldYard.h")
        cpp = read(SOURCE / "World" / "TaoistWorldYard.cpp")
        for token in (
            "USkyLightComponent", "USkyAtmosphereComponent", "UPostProcessComponent", "UPointLightComponent",
            "bRealTimeCapture = true", "bAtmosphereSunLight = true", "bUnbound = true", "AEM_Histogram",
            "AutoExposureMinBrightness = 0.03f", "AutoExposureMaxBrightness = 4.5f", "AutoExposureBias = 0.0f",
            "AutoExposureSpeedUp = 3.0f", "AutoExposureSpeedDown = 2.0f", "SetCastShadows(false)",
            "ELightUnits::Candelas", "SetIntensity(4.0f)", "SetIntensity(1.15f)",
        ):
            self.assertIn(token, cpp + h, token)
        self.assertNotIn("bAtmosphereSunLight = false", cpp)
        self.assertGreaterEqual(cpp.count("AddPointLight("), 4)
        self.assertIn("BuildLantern(FVector(-240.0f, -280.0f, 0.0f));", cpp)
        self.assertIn("BuildLantern(FVector(-240.0f, 280.0f, 0.0f));", cpp)
        # Door clearance must remain 220 wide by 360 high with its jambs decor non-colliding.
        self.assertIn("FVector(1050.0f, 0.0f, 480.0f), FVector(40.0f, 220.0f, 240.0f), WallPlaster", cpp)
        self.assertIn("FVector(1019.0f, Side * 119.0f, 176.0f), FVector(22.0f, 20.0f, 352.0f), WoodWarm, false", cpp)
        self.assertIn("UStaticMeshComponent* ATaoistWorldYard::AddBlock", cpp)
        self.assertIn("SetCollisionProfileName(bCollision ? FName(TEXT(\"BlockAll\")) : FName(TEXT(\"NoCollision\")));", cpp)

    def test_lighting_metrics_document_before_after_improvement(self):
        data = json.loads(read(VERIFY / "m11-light-metrics.json"))
        self.assertEqual(data["schema"], "taoistworld-m11-light-metrics-v1")
        old_hall = data["before_M1"]["m1-hall-approach"]
        old_yard = data["before_M1"]["m1-courtyard-approach"]
        after = data["after_M11"]
        self.assertEqual(set(after), {
            "m11-menu", "m11-exterior-start", "m11-exterior-walk", "m11-exterior-entrance",
            "m11-interior-forward", "m11-interior-roof", "m11-interior-toward-door",
        })
        self.assertGreater(old_hall["pct_below_8"], 10.0)
        self.assertGreater(old_yard["pct_below_8"], 5.0)
        self.assertLess(after["m11-exterior-entrance"]["pct_below_8"], 2.0)
        self.assertLess(after["m11-interior-forward"]["pct_below_8"], 1.0)
        self.assertLess(after["m11-interior-toward-door"]["pct_below_8"], 4.0)
        self.assertGreater(after["m11-interior-forward"]["mean_luma_code"], 60.0)
        self.assertGreater(after["m11-exterior-entrance"]["mean_luma_code"], 60.0)
        self.assertLess(max(item["pct_above_235"] for item in after.values()), 1.5)
        self.assertGreater(after["m11-interior-roof"]["mean_luma_code"], 60.0)
        self.assertEqual(len(after["m11-interior-roof"]["grid_3x4_mean_luma"]), 3)
        for key, item in data["before_M1"].items():
            with self.subTest(key=key):
                self.assertEqual(item["width"], 2560)
                self.assertEqual(item["height"], 1440)
        for key, item in after.items():
            self.assertEqual(item["width"], 2560)
            self.assertEqual(item["height"], 1440)
            self.assertEqual(len(item["sha256"]), 64)

    def test_final_screenshots_exist_as_valid_png(self):
        names = [
            "m11-menu.png", "m11-exterior-start.png", "m11-exterior-walk.png", "m11-exterior-entrance.png",
            "m11-interior-forward.png", "m11-interior-roof.png", "m11-interior-toward-door.png",
        ]
        for name in names:
            path = VERIFY / "m11-screenshots" / name
            with self.subTest(name=name):
                self.assertTrue(path.is_file())
                self.assertGreater(path.stat().st_size, 100000)
                self.assertEqual(path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        self.assertTrue((VERIFY / "m11-light-before-after.png").is_file())
        self.assertTrue((VERIFY / "m11-interior-contact-sheet.png").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
