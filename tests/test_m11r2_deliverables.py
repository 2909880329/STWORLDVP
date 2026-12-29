"""Standard-library checks for the M1.1-R2 mouse-look root-cause correction.

Evidence only: these checks do not claim physical mouse verification.
"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "docs" / "verification"
CLIENT = ROOT / "client" / "Unreal" / "TaoistWorld"
SOURCE = CLIENT / "Source" / "TaoistWorld"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class M11R2MouseLookContractTests(unittest.TestCase):
    def test_normal_mapping_is_positive_mousey_and_invert_is_configurable(self):
        header = read(SOURCE / "M1" / "TaoistWorldPlayerController.h")
        cpp = read(SOURCE / "M1" / "TaoistWorldPlayerController.cpp")
        self.assertIn("UCLASS(Config=Game)", header)
        self.assertIn("UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category=\"Input|Mouse Look\")", header)
        self.assertIn("bool bInvertMouseY = false;", header)
        self.assertIn("const float InversionSign = bInvertMouseY ? -1.0f : 1.0f;", cpp)
        self.assertIn("const float PitchDeltaDegrees = RawMouseY * MouseLookSensitivity * InversionSign;", cpp)
        self.assertIn("ApplyLookDelta(0.0f, PitchDeltaDegrees);", cpp)
        self.assertNotIn("ApplyLookDelta(0.0f, -Value.Get<float>() * MouseLookSensitivity);", cpp)
        self.assertIn("FParse::Param(FCommandLine::Get(), TEXT(\"InvertMouseY\"))", cpp)
        self.assertIn("FParse::Param(FCommandLine::Get(), TEXT(\"NoInvertMouseY\"))", cpp)
        self.assertIn("FParse::Param(FCommandLine::Get(), TEXT(\"M1LookDiag\"))", cpp)
        ini = read(CLIENT / "Config" / "DefaultGame.ini")
        self.assertIn("[/Script/TaoistWorld.TaoistWorldPlayerController]", ini)
        self.assertIn("bInvertMouseY=False", ini)
        # Default is normal: positive physical MouseY (up) -> positive pitch delta.
        self.assertNotIn("AddPitchInput(", cpp)
        self.assertNotIn("AddYawInput(", cpp)

    def test_raw_mousey_to_pitch_to_direction_diagnostic_fields_exist(self):
        cpp = read(SOURCE / "M1" / "TaoistWorldPlayerController.cpp")
        for token in (
            "TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=%.3f bInvertMouseY=%d",
            "processed_pitch_delta=%.3f pitch_before=%.3f pitch_after=%.3f applied_pitch_delta=%.3f direction=%s clamped=%d",
            "TAOISTWORLD_M11R2_MAPPING action=",
            "TAOISTWORLD_M11R2_LOOK_MAPPING_AUDIT total=%d yaw_entries=%d pitch_entries=%d yaw_modifier_count=%d pitch_modifier_count=%d",
        ):
            self.assertIn(token, cpp, token)
        # Source-level audit shows MouseX/MouseY have no modifiers and S/A do.
        self.assertEqual(cpp.count("AddNegateModifier(MappingContext, this, ForwardAction, EKeys::S)"), 1)
        self.assertEqual(cpp.count("AddNegateModifier(MappingContext, this, RightAction, EKeys::A)"), 1)
        self.assertEqual(cpp.count("MappingContext->MapKey(LookYawAction, EKeys::MouseX);"), 1)
        self.assertEqual(cpp.count("MappingContext->MapKey(LookPitchAction, EKeys::MouseY);"), 1)


class M11R2EvidenceTests(unittest.TestCase):
    def test_both_final_logs_show_corrected_direction_and_inversion(self):
        markers = [
            "TAOISTWORLD_M11R2_LOOK_MAPPING_AUDIT total=8 yaw_entries=1 pitch_entries=1 yaw_modifier_count=0 pitch_modifier_count=0",
            "TAOISTWORLD_M11R2_MAPPING action=IA_M1_LookYaw key=MouseX modifiers=0 modifier_classes=[] trigger_count=0",
            "TAOISTWORLD_M11R2_MAPPING action=IA_M1_LookPitch key=MouseY modifiers=0 modifier_classes=[] trigger_count=0",
            "TAOISTWORLD_M11R2_LOOK_CONFIG bInvertMouseY=0 sensitivity=0.450 max_abs_pitch=85.0 legacy_scales_enabled=1 legacy_yaw_scale=2.50 legacy_pitch_scale=-2.50 look_log=0",
            "TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=2.800 bInvertMouseY=0 sensitivity=0.450 processed_pitch_delta=1.260 pitch_before=0.000 pitch_after=1.260 applied_pitch_delta=1.260 direction=UP clamped=0",
            "TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=2.800 bInvertMouseY=1 sensitivity=0.450 processed_pitch_delta=-1.260 pitch_before=0.000 pitch_after=-1.260 applied_pitch_delta=-1.260 direction=DOWN clamped=0",
            "TAOISTWORLD_M11R2_MOUSE_Y_EVENT raw_mouse_y=-2.800 bInvertMouseY=0 sensitivity=0.450 processed_pitch_delta=-1.260 pitch_before=0.000 pitch_after=-1.260 applied_pitch_delta=-1.260 direction=DOWN clamped=0",
            "TAOISTWORLD_M11R2_MOUSE_Y_UP_INPUT raw_mouse_y=+40 engine_axis_scale=0.07 sensitivity=0.450 pitch_before=0.00 pitch_after=1.26 expected=+1.26 direction=UP normal_fps_look_up ok=1",
            "TAOISTWORLD_M11R2_MOUSE_Y_INVERT_OPTION raw_mouse_y=+40 bInvertMouseY=1 pitch_before=0.00 pitch_after=-1.26 expected=-1.26 direction=DOWN inverted_ok=1",
            "TAOISTWORLD_M11R2_MOUSE_Y_DOWN_INPUT raw_mouse_y=-40 pitch_before=0.00 pitch_after=-1.26 expected=-1.26 direction=DOWN normal_fps_look_down ok=1",
            "TAOISTWORLD_M11R2_MOUSE_Y_UPPER_CLAMP raw=+6000 pitch=85.00 limit=85 ok=1",
            "TAOISTWORLD_M11R2_MOUSE_Y_LOWER_CLAMP raw=-6000 pitch=-85.00 limit=85 ok=1 combined_clamp_ok=1",
            "TAOISTWORLD_M11R2_JUMP_INPUT pressed on_ground=1",
            "TAOISTWORLD_M11R2_EKEY key=E focus=M1_GuideSign toast_empty=0 ok=1",
            "TAOISTWORLD_M1_SMOKE_INTERACTION ok=1 id=M1_GuideSign prompt_empty=0 toast_empty=0",
            "TAOISTWORLD_M1_SMOKE_MOVE_END",
            "TAOISTWORLD_M1_SMOKE_COLLISION",
            "TAOISTWORLD_M11R2_SMOKE_OK move=1 collision=1 interaction=1 mouse_x_right=1 mouse_x_left=1 mouse_y_up=1 mouse_y_down=1 invert_option=1 pitch_clamp=1 jump=1 ekey=1",
            "LogExit: Exiting.",
        ]
        for name in ("m11r2-ue-smoke-gpu.log", "m11r2-ue-smoke.log"):
            text = read(VERIFY / name)
            for marker in markers:
                self.assertIn(marker, text, name)
            self.assertNotIn("Error:", text)
            self.assertNotIn("Fatal error", text)
            self.assertNotIn("Assertion failed", text)
            # Old wrong claim must not appear in the corrected log.
            self.assertNotIn("pitch_after=1.26 expected=+1.26 direction=UP ok=0", text)

    def test_report_is_honest_about_real_mouse_not_verified(self):
        report = read(VERIFY / "m11r2-report.md")
        self.assertIn("APP_ACCESS_TIMED_OUT", report)
        self.assertIn("尚未由负责人实际确认", report)
        old = read(VERIFY / "m11-report.md")
        self.assertIn("M1.1-R2 更正", old)
        for name in (
            "m11-exterior-start.png", "m11-exterior-walk.png", "m11-exterior-entrance.png",
            "m11-interior-forward.png", "m11-interior-roof.png", "m11-interior-toward-door.png", "m11-menu.png",
        ):
            path = VERIFY / "m11r2-screenshots" / name
            self.assertTrue(path.is_file())
            self.assertEqual(path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
