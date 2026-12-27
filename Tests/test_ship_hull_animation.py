import re
import unittest
from pathlib import Path

from lupa import LuaRuntime


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "RootDesk/MyDesk/ShipVisual/GVShipHullAnimation.mlua"


def extract_method(source, name):
    declaration = re.search(
        r"(?m)^\tmethod\s+[^\n]*\b" + re.escape(name) + r"\s*\(([^\n]*)\)\s*\n",
        source,
    )
    if declaration is None:
        raise AssertionError(f"production method not found: {name}")
    end = re.search(r"(?m)^\tend\s*$", source[declaration.end():])
    if end is None:
        raise AssertionError(f"method end not found: {name}")
    parameters = re.sub(
        r"\b(?:integer|string|number|boolean|table|Entity)\s+(\w+)",
        r"\1",
        declaration.group(1),
    )
    body = source[declaration.end():declaration.end() + end.start()]
    return f"function component:{name}({parameters})\n{body}\nend"


METHODS = (
    "Configure",
    "OnPreloadComplete",
    "IsGenerationCurrent",
    "FallbackToCanonical",
    "SetVisible",
    "ApplyVisibility",
    "OnUpdate",
    "SyncFrameVisual",
    "OnEndPlay",
)


class ShipHullAnimationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SCRIPT_PATH.read_text(encoding="utf-8")

    def make_runtime(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute(
            """
            function Vector2(x,y) return {x=x,y=y} end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            isvalid = function(value) return value ~= nil and value.valid ~= false end
            log = function(...) end
            warnings = {}
            log_warning = function(message) table.insert(warnings, message) end
            component = {}
            loadCount = 0
            resources = {}
            callbacks = {}
            _ResourceService = {
                PreloadAsync = function(self, ids, callback)
                    table.insert(callbacks, callback)
                end,
                LoadSpriteAndWait = function(self, ruid)
                    loadCount = loadCount + 1
                    return resources[ruid]
                end
            }
            """
        )
        for method in METHODS:
            lua.execute(extract_method(self.source, method))
        lua.execute(
            """
            function makeRenderer(ruid)
                return {SpriteRUID=ruid, SortingLayer="MapLayer0", OrderInLayer=0,
                    FlipX=false, FlipY=false, Enable=true}
            end
            function makeEntity(parent, ruid)
                return {valid=true, Parent=parent, SpriteRendererComponent=makeRenderer(ruid),
                    TransformComponent={Position=Vector3(0,0,0), Rotation=Vector3(0,0,0), Scale=Vector3(1,1,1)}}
            end
            function makeComponent()
                local hull = makeEntity(nil, "canonical")
                local frame = makeEntity(hull, "placeholder")
                local instance = {valid=true, Entity={valid=true}, _T={}, visible=true,
                    hullEntity=nil, frameEntity=nil, frameSeconds=0.1, frameElapsed=0,
                    frameIndex=1, ready=false}
                return setmetatable(instance, {__index=component}), hull, frame
            end
            function installResources(ids)
                for _, ruid in ipairs(ids) do
                    resources[ruid] = {Width=1448, Height=1086, PixelPerUnit=100}
                end
            end
            function configure(component, hull, frame, ids, offset)
                component:Configure(hull, frame, {frames=ids, frameSeconds=0.1,
                    frameScale=1.25, frameOffset=offset or Vector2(2,3)})
            end
            function completeLatest()
                callbacks[#callbacks]({})
            end
            """
        )
        return lua

    def test_stale_preload_callback_cannot_replace_new_hull(self):
        lua = self.make_runtime()
        lua.execute(
            """
            c,h,f = makeComponent()
            oldFrames={"old1","old2","old3","old4"}
            newFrames={"new1","new2","new3","new4"}
            installResources({"canonical","old1","old2","old3","old4","new1","new2","new3","new4"})
            configure(c,h,f,oldFrames)
            oldCallback=callbacks[1]
            configure(c,h,f,newFrames)
            oldCallback({})
            """
        )
        c, h, f = lua.globals().c, lua.globals().h, lua.globals().f
        self.assertFalse(c.ready)
        self.assertTrue(h.SpriteRendererComponent.Enable)
        self.assertFalse(f.SpriteRendererComponent.Enable)
        lua.execute("completeLatest()")
        self.assertTrue(c.ready)
        self.assertEqual(f.SpriteRendererComponent.SpriteRUID, "new1")
        self.assertFalse(h.SpriteRendererComponent.Enable)
        self.assertTrue(f.SpriteRendererComponent.Enable)

    def test_missing_animation_frame_falls_back_to_canonical_sprite(self):
        lua = self.make_runtime()
        lua.execute(
            """
            c,h,f = makeComponent()
            frames={"good1","missing","good3","good4"}
            installResources({"canonical","good1","good3","good4"})
            configure(c,h,f,frames)
            completeLatest()
            """
        )
        c, h, f = lua.globals().c, lua.globals().h, lua.globals().f
        self.assertFalse(c.ready)
        self.assertTrue(h.SpriteRendererComponent.Enable)
        self.assertFalse(f.SpriteRendererComponent.Enable)
        self.assertEqual(h.SpriteRendererComponent.SpriteRUID, "canonical")
        self.assertEqual(len(lua.globals().warnings), 1)

    def test_sync_mirrors_padding_offset_and_refreshes_sorting_each_update(self):
        lua = self.make_runtime()
        lua.execute(
            """
            c,h,f = makeComponent()
            frames={"f1","f2","f3","f4"}
            installResources({"canonical","f1","f2","f3","f4"})
            configure(c,h,f,frames,Vector2(2,3))
            completeLatest()
            h.SpriteRendererComponent.FlipX=true
            h.SpriteRendererComponent.FlipY=true
            h.SpriteRendererComponent.SortingLayer="ShipLayer"
            h.SpriteRendererComponent.OrderInLayer=11
            c:OnUpdate(0.01)
            """
        )
        target = lua.globals().f.SpriteRendererComponent
        transform = lua.globals().f.TransformComponent
        self.assertTrue(target.FlipX)
        self.assertTrue(target.FlipY)
        self.assertEqual(target.SortingLayer, "ShipLayer")
        self.assertEqual(target.OrderInLayer, 11)
        self.assertEqual(transform.Position.x, -2)
        self.assertEqual(transform.Position.y, -3)
        self.assertEqual(transform.Scale.x, 1.25)
        self.assertTrue(lua.globals().f.SpriteRendererComponent.Enable)
        self.assertFalse(lua.globals().h.SpriteRendererComponent.Enable)

    def test_frame_advance_wraps_and_syncs_even_without_a_frame_change(self):
        lua = self.make_runtime()
        lua.execute(
            """
            c,h,f = makeComponent()
            frames={"f1","f2","f3","f4"}
            installResources({"canonical","f1","f2","f3","f4"})
            configure(c,h,f,frames)
            completeLatest()
            h.SpriteRendererComponent.OrderInLayer=7
            c:OnUpdate(0.36)
            """
        )
        c, h, f = lua.globals().c, lua.globals().h, lua.globals().f
        self.assertEqual(c.frameIndex, 4)
        self.assertEqual(f.SpriteRendererComponent.SpriteRUID, "f4")
        self.assertEqual(f.SpriteRendererComponent.OrderInLayer, 7)
        self.assertAlmostEqual(c.frameElapsed, 0.06, places=6)
        lua.execute("c:OnUpdate(0.041)")
        self.assertEqual(c.frameIndex, 1)
        self.assertEqual(f.SpriteRendererComponent.SpriteRUID, "f1")

    def test_visibility_helper_prevents_duplicate_hulls_and_cleanup_invalidates_callback(self):
        lua = self.make_runtime()
        lua.execute(
            """
            c,h,f = makeComponent()
            frames={"f1","f2","f3","f4"}
            installResources({"canonical","f1","f2","f3","f4"})
            configure(c,h,f,frames)
            pending=callbacks[1]
            pending({})
            h.SpriteRendererComponent.Enable=true -- owner transform sync can re-enable it
            c:ApplyVisibility()
            c:SetVisible(false)
            """
        )
        c, h, f = lua.globals().c, lua.globals().h, lua.globals().f
        self.assertFalse(h.SpriteRendererComponent.Enable)
        self.assertFalse(f.SpriteRendererComponent.Enable)
        lua.execute("c:SetVisible(true); c:OnEndPlay(); pending({})")
        self.assertTrue(h.SpriteRendererComponent.Enable)
        self.assertFalse(f.SpriteRendererComponent.Enable)
        self.assertFalse(c.ready)


if __name__ == "__main__":
    unittest.main(verbosity=2)
