import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VISUAL = (ROOT / "RootDesk/MyDesk/ShipVisual/GVShipVisualClient.mlua").read_text(encoding="utf-8")
RANGE = (ROOT / "RootDesk/MyDesk/Combat/GVCannonTestRange.mlua").read_text(encoding="utf-8")


def method_body(source, name):
    declaration = re.search(
        r"(?m)^\tmethod\s+[^\n]*\b" + re.escape(name) + r"\s*\([^\n]*\)\s*$",
        source,
    )
    if declaration is None:
        raise AssertionError(f"method not found: {name}")
    start = declaration.end()
    end = re.search(r"(?m)^\tend\s*$", source[start:])
    if end is None:
        raise AssertionError(f"method end not found: {name}")
    return source[start : start + end.start()]


class FullHullIntegrationTests(unittest.TestCase):
    def test_formal_visual_spawns_and_attaches_hidden_child_renderer(self):
        body = method_body(VISUAL, "CreateLocalViews")
        self.assertIn('"GVLocalShipHullFrames"', body)
        self.assertIn("hullView:AttachChild(frameView)", body)
        self.assertIn('hullView:AddComponent("GVShipHullAnimation")', body)
        self.assertIn("frameRenderer.Enable = false", body)

    def test_formal_ship_change_reconfigures_animation_with_catalog_frames(self):
        body = method_body(VISUAL, "ApplySelectedShip")
        self.assertIn("self:GetHullFramesSignature(cannonDefinition)", body)
        self.assertIn("generation ~= self._T.shipVisualGeneration", body)
        self.assertIn("self:ConfigureHullAnimation(cannonDefinition)", body)
        configure = method_body(VISUAL, "ConfigureHullAnimation")
        self.assertIn("frames=frames", configure)
        self.assertIn("hullFrameScale", configure)
        self.assertIn("hullFrameOffset", configure)
        self.assertIn("hullFrameSeconds", configure)

    def test_formal_fallback_avoids_duplicate_native_and_custom_exhaust(self):
        ready = method_body(VISUAL, "IsFullHullAnimationReady")
        fallback = method_body(VISUAL, "SyncLegacyShipDetails")
        self.assertIn("self:GetHullFramesSignature(definition) == \"\"", ready)
        self.assertIn("if fullHullReady then", fallback)
        self.assertIn("engineRenderer.Enable = false", fallback)
        self.assertIn("engineRenderer.Enable = not hasLegacyExhaust", fallback)
        self.assertIn("self:SpawnShipDetails", fallback)

    def test_formal_owner_sync_delegates_mutual_visibility_to_component(self):
        body = method_body(VISUAL, "SyncOverlayTransforms")
        self.assertIn("hullAnimation:SetVisible(true)", body)
        self.assertIn("self:SyncLegacyShipDetails(self._T.cannonDefinition)", body)
        self.assertNotIn("hullRenderer.Enable = true\n\t\t\t\tforegroundRenderer", body)

    def test_formal_release_destroys_frame_child_before_canonical_hull(self):
        body = method_body(VISUAL, "ReleaseLocalViews")
        self.assertLess(body.index("self.localHullFrameView:Destroy()"), body.index("self.localHullView:Destroy()"))
        self.assertIn("self.localHullFrameView = nil", body)
        self.assertIn("self._T.hullAnimation = nil", body)

    def test_range_spawns_child_and_invalidates_prior_frame_generation_on_switch(self):
        start = method_body(RANGE, "StartRange")
        select = method_body(RANGE, "SelectShip")
        self.assertIn('"RangeShipHullFrames"', start)
        self.assertIn("self.shipView:AttachChild(self.shipFrameView)", start)
        self.assertIn('self.shipView:AddComponent("GVShipHullAnimation")', start)
        self.assertIn("self._T.hullAnimation:Configure(self.shipView, self.shipFrameView, {frames={}})", select)
        self.assertIn("serial ~= self._T.shipLoadSerial", select)
        self.assertIn("self:ConfigureShipHullFrames(spec)", select)

    def test_range_uses_ready_gate_and_releases_child_and_component_reference(self):
        sync = method_body(RANGE, "SyncLegacyShipDetails")
        release = method_body(RANGE, "ReleaseRange")
        self.assertIn("self:IsFullHullAnimationReady(spec)", sync)
        self.assertIn("self:ReleaseShipDetails()", sync)
        self.assertLess(release.index("self.shipFrameView:Destroy()"), release.index("self.shipView:Destroy()"))
        self.assertIn("self.shipFrameView = nil", release)
        self.assertIn("self._T.hullAnimation = nil", release)
        self.assertIn("self._T.shipSpec = nil", release)


if __name__ == "__main__":
    unittest.main(verbosity=2)
