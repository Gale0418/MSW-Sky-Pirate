"""Layered ship rendering regressions execute the production mLua methods in Lupa."""
import re
import json
import hashlib
import unittest
from pathlib import Path

from lupa import LuaRuntime


ROOT = Path(__file__).resolve().parents[1]
HULL_FIXTURES = ROOT / "evidence" / "shared-hull-rebuild"
HULL_ANIMATION = ROOT / "RootDesk/MyDesk/ShipVisual/GVShipHullAnimation.mlua"
VISUAL = ROOT / "RootDesk/MyDesk/ShipVisual/GVShipVisualClient.mlua"
RANGE = ROOT / "RootDesk/MyDesk/Combat/GVCannonTestRange.mlua"
TURRET = ROOT / "RootDesk/MyDesk/Combat/GVCannonTurret.mlua"
SHIP_CATALOG = ROOT / "RootDesk/MyDesk/Combat/GVCannonShipCatalog.mlua"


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
        r"\b(?:integer|string|number|boolean|table|Entity|Vector2|Vector3)\s+(\w+)",
        r"\1",
        declaration.group(1),
    )
    body = source[declaration.end():declaration.end() + end.start()]
    return f"function component:{name}({parameters})\n{body}\nend"


class LayeredShipRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hull_source = HULL_ANIMATION.read_text(encoding="utf-8")
        cls.visual_source = VISUAL.read_text(encoding="utf-8")
        cls.range_source = RANGE.read_text(encoding="utf-8")
        cls.turret_source = TURRET.read_text(encoding="utf-8")
        cls.catalog_source = SHIP_CATALOG.read_text(encoding="utf-8")

    def make_layer_runtime(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            function Vector2(x,y) return {x=x,y=y} end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            isvalid=function(v) return v~=nil and v.valid~=false end
            log=function(...) end
            warnings={}
            log_warning=function(message) table.insert(warnings,message) end
            component={}
            callbacks={}
            resources={}
            _ResourceService={
                PreloadAsync=function(self,ids,callback) table.insert(callbacks,callback) end,
                LoadSpriteAndWait=function(self,ruid) return resources[ruid] end
            }
            function makeRenderer(ruid)
                return {SpriteRUID=ruid,SortingLayer="MapLayer0",OrderInLayer=0,
                    FlipX=false,FlipY=false,Enable=true}
            end
            function makeTransform()
                local t={Position=Vector3(0,0,0),Rotation=Vector3(0,0,0),Scale=Vector3(1,1,1)}
                function t:ToWorldPoint(p)
                    return Vector3(self.Position.x+p.x*self.Scale.x,
                        self.Position.y+p.y*self.Scale.y,self.Position.z+p.z*self.Scale.z)
                end
                return t
            end
            function makeEntity(parent,ruid)
                return {valid=true,Parent=parent,SpriteRendererComponent=makeRenderer(ruid),TransformComponent=makeTransform()}
            end
            function makeLayerComponent()
                local hull=makeEntity(nil,"whole-hull")
                local mast=makeEntity(hull,"mast-placeholder")
                local rear=makeEntity(hull,"rear-placeholder")
                local front=makeEntity(hull,"whole-front")
                local c={valid=true,Entity={valid=true},_T={},visible=true,ready=false,
                    frameElapsed=0,frameIndex=1,frameSeconds=0.15,hullEntity=nil,frameEntity=nil,
                    rearEntity=nil,frontEntity=nil}
                return setmetatable(c,{__index=component}),hull,mast,rear,front
            end
            function defineLayerSet(prefix)
                local layers={canvasPixels=Vector2(1792,1088),frameSeconds=0.15,
                    rear={frames={},offset=Vector2(1.72,-0.01),order=0},
                    mast={frames={},offset=Vector2(1.72,-0.01),order=1},
                    front={frames={},offset=Vector2(1.72,-0.10),order=10}}
                local dims={rear={1600,970},mast={1400,850},front={1792,1088}}
                for _,key in ipairs({"rear","mast","front"}) do
                    for i=1,4 do
                        local ruid=prefix.."-"..key..i
                        table.insert(layers[key].frames,ruid)
                        local d=dims[key]
                        resources[ruid]={Width=d[1],Height=d[2],PixelPerUnit=100,
                            PivotPixel=Vector2(300+i*130,200+i*75),IsLoadComplete=true}
                    end
                end
                resources["whole-"..prefix]={Width=800,Height=500,PixelPerUnit=100,
                    PivotPixel=Vector2(400,250),IsLoadComplete=true}
                resources["whole-front-"..prefix]={Width=400,Height=250,PixelPerUnit=100,
                    PivotPixel=Vector2(200,125),IsLoadComplete=true}
                return layers
            end
            function configureLayers(c,h,m,r,f,layers)
                h.SpriteRendererComponent.SpriteRUID="whole-current"
                f.SpriteRendererComponent.SpriteRUID="whole-front-current"
                resources["whole-current"]={Width=800,Height=500,PixelPerUnit=100,
                    PivotPixel=Vector2(400,250),IsLoadComplete=true}
                resources["whole-front-current"]={Width=400,Height=250,PixelPerUnit=100,
                    PivotPixel=Vector2(200,125),IsLoadComplete=true}
                c:Configure(h,m,{layers=layers,rearEntity=r,frontEntity=f})
            end
            function complete(index) callbacks[index or #callbacks]({}) end
        """)
        for name in (
            "Configure", "ConfigureLayers", "OnPreloadComplete", "CompleteLayerPreload",
            "FallbackToCanonical", "SetVisible", "ApplyVisibility", "OnUpdate", "SyncLayerVisuals",
        ):
            lua.execute(extract_method(self.hull_source, name))
        return lua

    def test_named_static_layers_never_advance_and_four_frame_layers_do(self):
        lua = self.make_layer_runtime()
        lua.execute("""
            c,h,m,r,f=makeLayerComponent()
            bow=makeEntity(h,"bow-placeholder")
            sail=makeEntity(h,"sail-placeholder")
            stern=makeEntity(h,"stern-placeholder")
            layers={canvasPixels=Vector2(1792,1088),sourceCanvasPixels=Vector2(1608,978),frameSeconds=0.1,items={
                {role="bow",ruid="named-bow",offset=Vector2(160.8,97.8),order=5,registrationScale=Vector2(0.8,0.9),registrationOffset=Vector2(-1,-0.5)},
                {role="sail",frames={"named-sail1","named-sail2","named-sail3","named-sail4"},offset=Vector2(0,0),order=2,frameRegistrations={[3]={registrationScale=Vector2(0.8,0.9),registrationOffset=Vector2(0.2,-0.1)}}},
                {role="stern",ruid="named-stern",offset=Vector2(0,0),order=-2}}}
            for _,ruid in ipairs({"named-bow","named-stern","named-sail1","named-sail2","named-sail3","named-sail4"}) do
                resources[ruid]={Width=1792,Height=1088,PixelPerUnit=100,PivotPixel=Vector2(896,544),IsLoadComplete=true}
            end
            h.SpriteRendererComponent.SpriteRUID="whole-current"
            resources["whole-current"]={Width=800,Height=500,PixelPerUnit=100,PivotPixel=Vector2(400,250),IsLoadComplete=true}
            c:Configure(h,m,{layers=layers,layerEntities={bow=bow,sail=sail,stern=stern}})
            complete()
        """)
        lua.execute("c:OnUpdate(0.101)")
        c = lua.globals().c
        self.assertTrue(c.ready)
        self.assertEqual(lua.globals().bow.SpriteRendererComponent.SpriteRUID, "named-bow")
        self.assertEqual(lua.globals().stern.SpriteRendererComponent.SpriteRUID, "named-stern")
        self.assertEqual(lua.globals().sail.SpriteRendererComponent.SpriteRUID, "named-sail2")
        self.assertEqual(lua.globals().bow.SpriteRendererComponent.OrderInLayer, 5)
        self.assertEqual(lua.globals().sail.SpriteRendererComponent.OrderInLayer, 2)
        self.assertEqual(lua.globals().stern.SpriteRendererComponent.OrderInLayer, -2)
        self.assertAlmostEqual(c._T.layers.bow.offset.x, 1.792)
        self.assertAlmostEqual(c._T.layers.bow.offset.y, 1.088)
        self.assertAlmostEqual(c._T.layers.bow.frameScales[1].x, 0.8)
        self.assertAlmostEqual(c._T.layers.sail.frameScales[3].y, 0.9)
        lua.execute("c:OnUpdate(0.101)")
        self.assertEqual(lua.globals().bow.SpriteRendererComponent.SpriteRUID, "named-bow")
        self.assertEqual(lua.globals().stern.SpriteRendererComponent.SpriteRUID, "named-stern")
        self.assertEqual(lua.globals().sail.SpriteRendererComponent.SpriteRUID, "named-sail3")

    def test_three_layers_share_one_four_frame_clock(self):
        lua = self.make_layer_runtime()
        lua.execute("c,h,m,r,f=makeLayerComponent(); layers=defineLayerSet('sync'); configureLayers(c,h,m,r,f,layers); complete()")
        c, h, m, r, f = (lua.globals()[name] for name in ("c", "h", "m", "r", "f"))
        self.assertTrue(c.ready)
        self.assertFalse(h.SpriteRendererComponent.Enable)
        self.assertTrue(r.SpriteRendererComponent.Enable)
        self.assertTrue(m.SpriteRendererComponent.Enable)
        self.assertTrue(f.SpriteRendererComponent.Enable)
        for index in (2, 3, 4, 1):
            lua.execute("c:OnUpdate(0.151)")
            self.assertEqual(c.frameIndex, index)
            for entity, key in ((r, "rear"), (m, "mast"), (f, "front")):
                self.assertEqual(entity.SpriteRendererComponent.SpriteRUID, lua.globals().layers[key].frames[index])

    def test_each_layer_compensates_its_own_pivot_and_mirrors_offsets(self):
        lua = self.make_layer_runtime()
        lua.execute("c,h,m,r,f=makeLayerComponent(); layers=defineLayerSet('pivot'); configureLayers(c,h,m,r,f,layers); complete(); h.SpriteRendererComponent.FlipX=true; c:SyncLayerVisuals()")
        c, h, r, m, f = (lua.globals()[name] for name in ("c", "h", "r", "m", "f"))
        for key, entity, index in (("rear", r, 1), ("mast", m, 2), ("front", f, 3)):
            layer = c._T.layers[key]
            sprite = layer.sprites[1]
            scale = layer.scale
            frame_scale = layer.frameScales[1]
            expected_x = ((sprite.PivotPixel.x - sprite.Width * 0.5) / sprite.PixelPerUnit * frame_scale.x + layer.offset.x) * -1
            expected_y = (sprite.PivotPixel.y - sprite.Height * 0.5) / sprite.PixelPerUnit * frame_scale.y + layer.offset.y
            self.assertAlmostEqual(entity.TransformComponent.Position.x, expected_x, places=7)
            self.assertAlmostEqual(entity.TransformComponent.Position.y, expected_y, places=7)
            self.assertAlmostEqual(entity.TransformComponent.Scale.x, frame_scale.x, places=7)
            self.assertAlmostEqual(entity.TransformComponent.Scale.y, frame_scale.y, places=7)
        self.assertNotAlmostEqual(r.TransformComponent.Position.x, m.TransformComponent.Position.x)
        self.assertEqual(h.SpriteRendererComponent.FlipX, True)

    def test_registration_scale_anchors_layer_top_and_raises_bottom_with_noncenter_pivot(self):
        lua = self.make_layer_runtime()
        lua.execute("""
            c,h,m,r,f=makeLayerComponent()
            layers=defineLayerSet('registration')
            layers.mast.registrationScale=Vector2(1,0.9)
            for i=1,4 do
                local sprite=resources[layers.mast.frames[i]]
                sprite.PixelPerUnit=150
                sprite.PivotPixel=Vector2(417,731)
            end
            configureLayers(c,h,m,r,f,layers)
            complete()
        """)
        c, mast = lua.globals().c, lua.globals().m
        layer = c._T.layers.mast
        sprite = layer.sprites[1]
        transform = mast.TransformComponent
        canvas = c._T.canvasPixels
        expected_top = layer.offset.y + canvas.y / 200
        unscaled_bottom = layer.offset.y - canvas.y / 200
        top_world = transform.Position.y + (sprite.Height - sprite.PivotPixel.y) / sprite.PixelPerUnit * transform.Scale.y
        bottom_world = transform.Position.y - sprite.PivotPixel.y / sprite.PixelPerUnit * transform.Scale.y
        self.assertAlmostEqual(layer.frameScales[1].x, canvas.x / 100 * 150 / sprite.Width)
        self.assertAlmostEqual(layer.frameScales[1].y, canvas.y / 100 * 150 / sprite.Height * 0.9)
        self.assertAlmostEqual(top_world, expected_top, places=7)
        self.assertAlmostEqual(bottom_world - unscaled_bottom, canvas.y / 100 * 0.1, places=7)

    def test_one_bad_layer_metadata_keeps_only_the_complete_fallback_visible(self):
        lua = self.make_layer_runtime()
        lua.execute("""
            c,h,m,r,f=makeLayerComponent()
            layers=defineLayerSet('bad')
            resources[layers.mast.frames[3]]=nil
            configureLayers(c,h,m,r,f,layers)
            complete()
        """)
        c, h, m, r, f = (lua.globals()[name] for name in ("c", "h", "m", "r", "f"))
        self.assertFalse(c.ready)
        self.assertTrue(c._T.layerFailed)
        self.assertEqual(h.SpriteRendererComponent.SpriteRUID, "whole-current")
        self.assertTrue(h.SpriteRendererComponent.Enable)
        self.assertFalse(r.SpriteRendererComponent.Enable)
        self.assertFalse(m.SpriteRendererComponent.Enable)
        self.assertFalse(f.SpriteRendererComponent.Enable)
        self.assertEqual(len(lua.globals().warnings), 1)

    def test_layered_metadata_fallback_never_spawns_legacy_engine_or_detail_helpers(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            isvalid=function(v) return v~=nil and v.valid~=false end
            component={}
            helperSpawnCount=0
            visibleSyncCount=0
            function component:SpawnShipDetails(...) helperSpawnCount=helperSpawnCount+1 end
            function component:ApplyShipHullFrameVisibility(...) visibleSyncCount=visibleSyncCount+1 end
            function makeView()
                local view={valid=true,destroyed=false}
                function view:Destroy() self.destroyed=true end
                return view
            end
            client=setmetatable({_T={hullAnimation={ready=false,_T={layerFailed=true}},
                    detailViews={makeView()},detailViewsInitialized=true},
                localEngineView={valid=true,SpriteRendererComponent={Enable=true}}},
                {__index=component})
            range=setmetatable({_T={hullAnimation={ready=false,_T={layerFailed=true}},
                    detailViews={makeView()},detailViewsInitialized=true}},
                {__index=component})
            layeredSpec={layers={rear={frames={"a","b","c","d"}}},
                animations={{frames={"legacy-engine-1","legacy-engine-2","legacy-engine-3","legacy-engine-4"}}}}
        """)
        for name in ("ReleaseShipDetails", "SyncLegacyShipDetails"):
            lua.execute(extract_method(self.visual_source, name))
        lua.execute("clientLegacySync=component.SyncLegacyShipDetails")
        lua.execute(extract_method(self.range_source, "SyncLegacyShipDetails"))
        lua.execute("client.SyncLegacyShipDetails=clientLegacySync; client:SyncLegacyShipDetails(layeredSpec); range:SyncLegacyShipDetails(layeredSpec)")
        client, range = lua.globals().client, lua.globals().range
        self.assertFalse(client.localEngineView.SpriteRendererComponent.Enable)
        self.assertEqual(len(client._T.detailViews), 0)
        self.assertEqual(len(range._T.detailViews), 0)
        self.assertFalse(client._T.detailViewsInitialized)
        self.assertFalse(range._T.detailViewsInitialized)
        self.assertEqual(lua.globals().helperSpawnCount, 0)
        self.assertEqual(lua.globals().visibleSyncCount, 1)

    def test_stale_layer_preload_callback_is_ignored_after_ship_switch(self):
        lua = self.make_layer_runtime()
        lua.execute("""
            c,h,m,r,f=makeLayerComponent()
            first=defineLayerSet('old')
            configureLayers(c,h,m,r,f,first)
            oldCallback=callbacks[1]
            second=defineLayerSet('new')
            configureLayers(c,h,m,r,f,second)
            oldCallback({})
        """)
        c, h, r = (lua.globals()[name] for name in ("c", "h", "r"))
        self.assertFalse(c.ready)
        self.assertEqual(h.SpriteRendererComponent.SpriteRUID, "whole-current")
        self.assertEqual(r.SpriteRendererComponent.SpriteRUID, "rear-placeholder")
        lua.execute("complete(2)")
        self.assertTrue(c.ready)
        self.assertEqual(h.SpriteRendererComponent.SpriteRUID, "new-rear1")
        self.assertEqual(r.SpriteRendererComponent.SpriteRUID, "new-rear1")

    def test_aspect_ratio_variance_normalizes_per_axis_and_per_frame(self):
        lua = self.make_layer_runtime()
        lua.execute("""
            c,h,m,r,f=makeLayerComponent()
            layers=defineLayerSet("anisotropic")
            resources[layers.rear.frames[1]].Width=1620
            resources[layers.rear.frames[1]].Height=971
            resources[layers.mast.frames[1]].Width=1620
            resources[layers.mast.frames[1]].Height=971
            resources[layers.front.frames[1]].Width=1583
            resources[layers.front.frames[1]].Height=994
            resources[layers.front.frames[1]].PixelPerUnit=150
            resources[layers.front.frames[2]].Width=1608
            resources[layers.front.frames[2]].Height=978
            resources[layers.front.frames[2]].PixelPerUnit=150
            configureLayers(c,h,m,r,f,layers)
            complete()
        """)
        c, f = lua.globals().c, lua.globals().f
        self.assertTrue(c.ready)
        self.assertFalse(c._T.layerFailed or False)
        first = c._T.layers.front.frameScales[1]
        self.assertAlmostEqual(first.x, 1792 * 1.5 / 1583, places=7)
        self.assertAlmostEqual(first.y, 1088 * 1.5 / 994, places=7)
        self.assertNotAlmostEqual(first.x, first.y, places=2)
        self.assertAlmostEqual(f.TransformComponent.Scale.x, first.x, places=7)
        self.assertAlmostEqual(f.TransformComponent.Scale.y, first.y, places=7)
        lua.execute("c:OnUpdate(0.151)")
        second = c._T.layers.front.frameScales[2]
        self.assertEqual(f.SpriteRendererComponent.SpriteRUID, "anisotropic-front2")
        self.assertAlmostEqual(f.TransformComponent.Scale.x, second.x, places=7)
        self.assertAlmostEqual(f.TransformComponent.Scale.y, second.y, places=7)

    def test_layered_cannon_socket_uses_canonical_canvas_not_sprite_frame(self):
        # Per-frame source dimensions and PPU differ, but the socket remains in
        # fixed canonical pixels converted at the approved 100 px/world-unit rate.
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return setmetatable({x=x,y=y,z=z},{__add=function(a,b) return Vector3(a.x+b.x,a.y+b.y,a.z+b.z) end}) end
            isvalid=function(v) return v~=nil and v.valid~=false end
            component={}
            function makeTransform()
                local t={Position=Vector3(0,0,0),Scale=Vector3(1,1,1),WorldRotation=Vector3(0,0,0)}
                function t:ToWorldPoint(p) return Vector3(self.Position.x+p.x*self.Scale.x,self.Position.y+p.y*self.Scale.y,0) end
                return t
            end
            local controller={ready=false,mountFacing=0}
            function controller:SetMountFacing(value) self.mountFacing=value end
            turret={valid=true,TransformComponent=makeTransform()}
            function turret:GetChildByName(name,deep) return nil end
            function turret:GetComponent(name) return controller end
            map={valid=true,TransformComponent={}}
            function map.TransformComponent:ToLocalPoint(p) return p end
            client={valid=true,appliedShipId="forest",_T={cannonSpawnRetry=0,
                cannonDefinition={socket=Vector2(522,645.25),turretScale=0.345},
                hullAnimation={ready=true,frameIndex=1,_T={layerMode=true,canvasPixels=Vector2(1792,1088),layers={rear={sprites={}}}}}},
                shipHullSprite=nil,
                localHullView={valid=true,TransformComponent=makeTransform()},localCannonTurret=turret,
                Entity={valid=true,CurrentMap=map}}
            client._T.hullAnimation._T.layers.rear.sprites[1]={Width=1583,Height=994,PixelPerUnit=150,IsLoadComplete=true,
                PivotPixel=Vector2(791.5,497)}
            client._T.hullAnimation._T.layers.rear.sprites[4]={Width=1620,Height=971,PixelPerUnit=75,IsLoadComplete=true,
                PivotPixel=Vector2(810,485.5)}
            client.localHullView.TransformComponent.Position=Vector3(-1.8,-1.1,0)
            client.localHullView.TransformComponent.Scale=Vector3(0.4,0.4,1)
            setmetatable(client,{__index=component})
            function client:EnsureCannonTurret() end
            function client:GetMapFlipX() return false end
            function client:GetMapSortingLayer() return "MapLayer0" end
        """)
        lua.execute(extract_method(self.visual_source, "SyncCannonTurret"))
        client = lua.globals().client
        lua.execute("client:SyncCannonTurret(0)")
        first = client.localCannonTurret.TransformComponent.Position
        lua.execute("client._T.hullAnimation._T.layers.rear.sprites[1]=client._T.hullAnimation._T.layers.rear.sprites[4]; client:SyncCannonTurret(0)")
        fourth = client.localCannonTurret.TransformComponent.Position
        expected_x = -3.296
        expected_y = -0.695
        self.assertAlmostEqual(first.x, expected_x)
        self.assertAlmostEqual(fourth.x, expected_x)
        self.assertAlmostEqual(first.y, expected_y)
        self.assertAlmostEqual(fourth.y, expected_y)
        self.assertAlmostEqual(client.localCannonTurret.TransformComponent.Scale.x, 0.138)
        self.assertAlmostEqual(client.localCannonTurret.TransformComponent.Scale.y, 0.138)

    def test_range_layer_configuration_uses_plus_two_base_and_front_override(self):
        lua = self.make_layer_runtime()
        lua.execute(extract_method(self.range_source, "ConfigureShipHullFrames"))
        lua.execute("""
            c,h,m,r,f=makeLayerComponent()
            layers=defineLayerSet("range")
            range={_T={hullAnimation=c},shipView=h,shipFrameView=m,shipRearView=r,foregroundView=f}
            setmetatable(range,{__index=component})
            function range:HasValidHullFrames(spec) return false end
            spec={id="sample",layers=layers}
            range:ConfigureShipHullFrames(spec)
            complete()
        """)
        c, h, m, r, f = (lua.globals()[name] for name in ("c", "h", "m", "r", "f"))
        self.assertTrue(c.ready)
        self.assertEqual(r.SpriteRendererComponent.OrderInLayer, 2)
        self.assertEqual(m.SpriteRendererComponent.OrderInLayer, 3)
        self.assertEqual(f.SpriteRendererComponent.OrderInLayer, 10)

    def test_ship_navigation_bounds_union_all_layers_and_all_frames(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            isvalid=function(v) return v~=nil and v.valid~=false end
            component={}
            visual={_T={hullAnimation={ready=true,_T={layerMode=true,canvasPixels=Vector2(1792,1088),layers={}}}}}
            setmetatable(visual,{__index=component})
            function makeBoundEntity(x,y,sx,sy)
                local t={Position=Vector3(x,y,0),Scale=Vector3(sx,sy,1)}
                function t:ToWorldPoint(p) return Vector3(self.Position.x+p.x*self.Scale.x,self.Position.y+p.y*self.Scale.y,0) end
                return {valid=true,TransformComponent=t,SpriteRendererComponent={FlipX=false,FlipY=false}}
            end
            function sprite(w,h,px,py,ppu)
                return {Width=w,Height=h,PixelPerUnit=ppu or 100,PivotPixel=Vector2(px,py),IsLoadComplete=true}
            end
            local layers=visual._T.hullAnimation._T.layers
            layers.rear={offset=Vector2(1.72,-0.01),entity=makeBoundEntity(-30,18,1.2,0.7),sprites={sprite(100,100,50,50),sprite(1620,971,0,971,150),sprite(200,100,0,0,75),sprite(200,100,200,100,300)}}
            layers.mast={offset=Vector2(1.72,-0.01),entity=makeBoundEntity(44,-12,0.8,1.3),sprites={sprite(100,100,50,50),sprite(1610,978,0,978,75),sprite(100,100,100,100),sprite(100,100,50,50)}}
            layers.front={offset=Vector2(1.72,-0.10),entity=makeBoundEntity(6,0,0.5,0.5),sprites={sprite(200,100,100,50),sprite(1572,1001,0,1001,150),sprite(200,100,200,0,300),sprite(200,100,100,50)}}
            visual.localHullView=makeBoundEntity(10,20,0.4,0.4)
            visual.localHullView.SpriteRendererComponent.FlipX=true
            visual.localHullView.SpriteRendererComponent.FlipY=true
        """)
        lua.execute(extract_method(self.visual_source, "GetBattleShipWorldBounds"))
        bounds = lua.globals().visual.GetBattleShipWorldBounds(lua.globals().visual)
        self.assertAlmostEqual(bounds.minX, 5.728)
        self.assertAlmostEqual(bounds.maxX, 12.896)
        self.assertAlmostEqual(bounds.minY, 17.828)
        self.assertAlmostEqual(bounds.maxY, 22.216)

        # Frame changes may replace native dimensions, PPU, pivots and child
        # transforms, but normalized-canvas bounds remain fixed to the anchor.
        lua.execute("""
            visual._T.hullAnimation.frameIndex=4
            for _,key in ipairs({"rear","mast","front"}) do
                local layer=visual._T.hullAnimation._T.layers[key]
                layer.entity.TransformComponent.Position=Vector3(900,-700,0)
                layer.entity.TransformComponent.Scale=Vector3(3.5,0.1,1)
                layer.sprites[4].Width=3000
                layer.sprites[4].Height=400
                layer.sprites[4].PixelPerUnit=37
                layer.sprites[4].PivotPixel=Vector2(2999,1)
            end
        """)
        next_bounds = lua.globals().visual.GetBattleShipWorldBounds(lua.globals().visual)
        for axis in ("minX", "maxX", "minY", "maxY"):
            self.assertAlmostEqual(next_bounds[axis], bounds[axis])

        # Registration uses canonical canvas metadata, so a negative X offset
        # extends the union even when frame sprites have unrelated dimensions.
        lua.execute("""
            local mast=visual._T.hullAnimation._T.layers.mast
            mast.registrationScale=Vector2(0.9725,0.9087)
            mast.registrationOffset=Vector2(-2.110975,-0.354331)
        """)
        registered = lua.globals().visual.GetBattleShipWorldBounds(lua.globals().visual)
        self.assertGreater(registered.maxX, bounds.maxX)
        lua.execute("""
            for _,key in ipairs({"rear","mast","front"}) do
                local layer=visual._T.hullAnimation._T.layers[key]
                layer.sprites[1].Width=9000
                layer.sprites[1].PixelPerUnit=17
                layer.sprites[1].PivotPixel=Vector2(0,9000)
            end
        """)
        registered_next = lua.globals().visual.GetBattleShipWorldBounds(lua.globals().visual)
        for axis in ("minX", "maxX", "minY", "maxY"):
            self.assertAlmostEqual(registered_next[axis], registered[axis])

    def test_mount_115_percent_scale_keeps_cannon_footpoint_world_anchor(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            isvalid=function(v) return v~=nil and v.valid~=false end
            log=function(...) end
            log_warning=function(...) end
            component={}
            callbacks={}
            _ResourceService={
                PreloadAsync=function(self,ids,callback) table.insert(callbacks,callback) end,
                LoadSpriteAndWait=function(self,ruid) return self.sprites[ruid] end,
                sprites={}
            }
            function transform()
                return {Position=Vector3(0,0,0),Scale=Vector3(1,1,1),Rotation=Vector3(0,0,0)}
            end
            function art(ruid,pivot)
                _ResourceService.sprites[ruid]={IsLoadComplete=true,Width=1600,Height=1000,PixelPerUnit=100,PivotPixel=pivot}
            end
            function mk(ruid)
                return {valid=true,TransformComponent=transform(),SpriteRendererComponent={Enable=false,SpriteRUID=ruid}}
            end
        """)
        for name in ("LoadArtwork", "SetMountFacing", "UpdateBaseFootLocal"):
            lua.execute(extract_method(self.turret_source, name))
        lua.execute("""
            c=setmetatable({valid=true,Entity={valid=true,TransformComponent=transform()},_T={},
                mountSize="S",barrelSize="S",baseRuid="base",rearBaseRuid="rear",barrelRuid="barrel",
                baseSocketPixel=Vector2(524,573),rearBaseSocketPixel=Vector2(549,619),rearArtworkScale=0.87,
                barrelSocketPixel=Vector2(427,492),muzzlePixel=Vector2(1432,534),barrelArtworkScale=0.88,
                barrelLengthScale=0.8,mountHeightScale=1.15,mountFootPixelY=200,mountFootCenterPixelX=524,mountLift=0,mountFacing=-1,
                facing=-1,
                ready=false,baseView=mk("base"),rearBaseView=mk("rear"),pivot=mk("pivot"),barrelView=mk("barrel")},
                {__index=component})
            c.Entity.TransformComponent.Position=Vector3(-3.296,-0.695,0)
            c.Entity.TransformComponent.Scale=Vector3(0.138,0.138,1)
            art("base",Vector2(524,573)); art("rear",Vector2(549,619)); art("barrel",Vector2(427,492))
            c:LoadArtwork()
            callbacks[1]({})
        """)
        c = lua.globals().c
        self.assertAlmostEqual(c.mountLift, 0.5595, places=7)
        base = c.baseView.TransformComponent
        pivot_y = lua.globals()._ResourceService.sprites.base.PivotPixel.y
        foot_local_y = base.Position.y + base.Scale.y * (c.mountFootPixelY - pivot_y) / 100
        foot_world_y = c.Entity.TransformComponent.Position.y + c.Entity.TransformComponent.Scale.y * foot_local_y
        self.assertAlmostEqual(foot_world_y, -1.20974, places=6)
        self.assertAlmostEqual(c.baseFootLocal.x, 0, places=7)
        self.assertAlmostEqual(c.baseFootLocal.y, -3.73, places=7)
        lua.execute("c:SetMountFacing(1)")
        base = c.baseView.TransformComponent
        foot_local_y_after_mirror = base.Position.y + base.Scale.y * (c.mountFootPixelY - 573) / 100
        foot_world_y_after_mirror = c.Entity.TransformComponent.Position.y + c.Entity.TransformComponent.Scale.y * foot_local_y_after_mirror
        self.assertAlmostEqual(foot_world_y_after_mirror, foot_world_y, places=7)
        self.assertAlmostEqual(c.baseFootLocal.x, 0, places=7)
        self.assertAlmostEqual(c.baseFootLocal.y, -3.73, places=7)


    def test_layer_overlay_sync_preserves_atomic_fallback_front_visibility(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return setmetatable({x=x,y=y,z=z},{__add=function(a,b) return Vector3(a.x+b.x,a.y+b.y,a.z+b.z) end}) end
            isvalid=function(v) return v~=nil and v.valid~=false end
            component={}
            function transform()
                local t={Position=Vector3(0,0,0),WorldPosition=Vector3(2,3,4),
                    Scale=Vector3(1,1,1),Rotation=Vector3(0,0,0),WorldRotation=Vector3(0,0,0)}
                function t:ToWorldPoint(p) return Vector3(self.Position.x+p.x,self.Position.y+p.y,self.Position.z+p.z) end
                return t
            end
            function view(enabled)
                return {valid=true,TransformComponent=transform(),
                    SpriteRendererComponent={Enable=enabled,FlipX=false,SortingLayer="Map",OrderInLayer=0}}
            end
            client=setmetatable({_T={hullAnimation={_T={layerMode=true},SetVisible=function(self,v) self.visible=v end},
                        cannonDefinition={layers={rear={frames={"1","2","3","4"}}}}},
                    Entity={CurrentMap={TransformComponent={ToLocalPoint=function(self,p) return p end}},
                        TransformComponent=transform()},
                    appliedShipId="forest",localHullView=view(true),localEngineView=view(false),
                    localForegroundView=view(false)}, {__index=component})
            function client:GetHullVisualOffset() return Vector2(0,0) end
            function client:GetMapFlipX() return false end
            function client:GetMapSortingLayer() return "Map" end
            function client:GetEngineOffset() return Vector2(0,0) end
            function client:GetMapFrontOrder() return 10 end
            function client:IsBattleDeckMap() return false end
            function client:SyncLegacyShipDetails() end
            function client:GetHullFramesSignature() return "" end
            function client:GetLayersSignature(definition)
                return definition and definition.layers and "layer-signature" or ""
            end
        """)
        lua.execute(extract_method(self.visual_source, "SyncOverlayTransforms"))
        lua.execute("client:SyncOverlayTransforms()")
        client = lua.globals().client
        self.assertTrue(client._T.hullAnimation.visible)
        self.assertFalse(client.localForegroundView.SpriteRendererComponent.Enable)

        # Legacy hulls keep the existing behavior and force the foreground on.
        lua.execute("client._T.hullAnimation._T.layerMode=false; client._T.cannonDefinition={}; client.localForegroundView.SpriteRendererComponent.Enable=false; client:SyncOverlayTransforms()")
        self.assertTrue(client.localForegroundView.SpriteRendererComponent.Enable)

    def test_full_animation_readiness_accepts_layer_signature_without_legacy_hull_frames(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            component={}
            visual=setmetatable({_T={hullAnimation={ready=true}}},{__index=component})
            function visual:GetHullFramesSignature() return "" end
            function visual:GetLayersSignature(definition) return definition.layers and "valid-layers" or "" end
        """)
        lua.execute(extract_method(self.visual_source, "IsFullHullAnimationReady"))
        visual = lua.globals().visual
        self.assertTrue(visual.IsFullHullAnimationReady(visual, lua.table_from({"layers": lua.table()})))
        lua.execute("visual._T.hullAnimation.ready=false")
        self.assertFalse(visual.IsFullHullAnimationReady(visual, lua.table_from({"layers": lua.table()})))
        self.assertFalse(visual.IsFullHullAnimationReady(visual, lua.table()))

    def test_all_fourteen_catalog_entries_use_shared_geometry_and_preserve_skin_assets(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            Vector2=function(x,y) return {x=x,y=y} end
            component={}
            catalog=setmetatable({}, {__index=component})
        """)
        for name in ("MakeLayerRegistration", "FinalizeSharedGeometry", "Get"):
            lua.execute(extract_method(self.catalog_source, name))
        catalog = lua.globals().catalog
        fleet_ids = ("small_sampan", "forest", "red", "gear", "merchant", "sky", "maple", "lith", "ereve", "rien", "leafre", "edelstein", "herbtown", "aqua")
        flame_registry = json.loads((ROOT / "Assets/Ships/Layers/FleetV2/small_sampan/uploaded-ruids.json").read_text(encoding="utf-8"))
        shared_rear = "09438dd47fef4d1e9b36304ec0028a22"
        mast_ruids = set()
        stern_ruids = set()
        rear_fits = json.loads((HULL_FIXTURES / "rear-native-fits.json").read_text(encoding="utf-8"))["fits"]
        for ship_id in fleet_ids:
            spec = catalog.Get(catalog, ship_id)
            self.assertEqual(spec.id, ship_id)
            manifest = json.loads((ROOT / f"Assets/Ships/Layers/FleetV2/{ship_id}/manifest.json").read_text(encoding="utf-8"))
            uploaded = json.loads((ROOT / f"Assets/Ships/Layers/FleetV2/{ship_id}/uploaded-ruids.json").read_text(encoding="utf-8"))
            items = spec.layers["items"]
            roles = [items[i].role for i in range(1, len(items) + 1)]
            expected_roles = ["stern", "bow", "mast", "sail"] + (["mechanism"] if ship_id == "gear" else []) + ["flame", "platform"]
            self.assertEqual(roles, expected_roles)
            by_role = {items[i].role: items[i] for i in range(1, len(items) + 1)}
            if ship_id == "small_sampan":
                self.assertEqual(by_role["stern"].ruid, shared_rear)
            if ship_id == "forest":
                self.assertEqual(by_role["stern"].ruid, "8b0de93c3dee459d93a61713375348d3")
            stern_ruids.add(by_role["stern"].ruid)
            self.assertIsNone(by_role["stern"].frameRegistrations)
            self.assertAlmostEqual(by_role["stern"].registrationScale.x, rear_fits[ship_id]["scale"][0], places=9)
            self.assertAlmostEqual(by_role["stern"].registrationScale.y, rear_fits[ship_id]["scale"][1], places=9)
            self.assertAlmostEqual(by_role["stern"].registrationOffset.x, rear_fits[ship_id]["offset"][0], places=9)
            self.assertAlmostEqual(by_role["stern"].registrationOffset.y, rear_fits[ship_id]["offset"][1], places=9)
            self.assertEqual(by_role["bow"].ruid, uploaded["bow"])
            self.assertEqual(by_role["mast"].ruid, manifest["currentMast"]["ruid"])
            mast_ruids.add(by_role["mast"].ruid)
            self.assertIsNone(by_role["mast"].frames)
            self.assertEqual([by_role["sail"].frames[i] for i in range(1, 5)], [sail["ruid"] for sail in manifest["currentSails"]])
            self.assertEqual([by_role["flame"].frames[i] for i in range(1, 5)], [flame_registry[f"flame-f{i}"] for i in range(4)])
            if ship_id == "gear":
                self.assertEqual([by_role["mechanism"].frames[i] for i in range(1, 5)], [uploaded[f"mechanism-f{i}"] for i in range(4)])
                self.assertEqual(by_role["mechanism"].order, 2)
                self.assertEqual(len(by_role["mechanism"].frameRegistrations), 4)
            self.assertEqual({name: by_role[name].order for name in ("bow", "mast", "sail", "platform", "stern", "flame")},
                             {"bow": 5, "mast": 3, "sail": 2, "platform": -2, "stern": -3, "flame": -4})
            self.assertEqual(by_role["mechanism"].order if ship_id == "gear" else 2, 2)
            self.assertEqual(spec.foregroundRuid, uploaded["bow"])
            self.assertEqual(len(spec.animations), 0)
            self.assertAlmostEqual(spec.turretScale, 0.38)
            self.assertAlmostEqual(spec.visualDeckLift, 0.30)
            self.assertAlmostEqual(spec.deckContactPx.x, 266.35)
            self.assertAlmostEqual(spec.deckContactPx.y, 667.48)
            self.assertEqual((spec.deckContactCanvasPixels.x, spec.deckContactCanvasPixels.y), (1792, 1088))
            self.assertEqual((spec.socket.x, spec.socket.y), (266.35, 667.48))
            self.assertEqual((spec.layers.canvasPixels.x, spec.layers.canvasPixels.y), (1792, 1088))
            self.assertEqual((spec.layers.sourceCanvasPixels.x, spec.layers.sourceCanvasPixels.y), (1792, 1088))
            mast = by_role["mast"]
            self.assertAlmostEqual(mast.offset.x, 0)
            self.assertAlmostEqual(mast.offset.y, 0)
            platform = by_role["platform"]
            self.assertEqual(platform.ruid, "bebb9291622341898d79853200a84f66")
            self.assertAlmostEqual(platform.registrationScale.x, 0.201342425557)
            self.assertAlmostEqual(platform.registrationScale.y, 0.201342425557)
            self.assertEqual((platform.offset.x, platform.offset.y), (0, 0))
            self.assertAlmostEqual(platform.registrationOffset.x, -6.285950128)
            self.assertAlmostEqual(platform.registrationOffset.y, -5.679503112)
            self.assertEqual(by_role["flame"].order, -4)
            self.assertEqual(len(by_role["stern"].frames) if by_role["stern"].frames is not None else 1, 1)
            self.assertEqual(len(mast.frames) if mast.frames is not None else 1, 1)
            self.assertEqual(len(by_role["sail"].frames), 4)
            self.assertEqual(len(by_role["flame"].frames), 4)
            if "thumbnail" in uploaded:
                self.assertEqual(spec.hullRuid, uploaded["thumbnail"])
            elif ship_id != "small_sampan":
                legacy = json.loads((ROOT / f"Assets/Ships/Layers/FleetV1/{ship_id}/uploaded-ruids.json").read_text(encoding="utf-8"))
                legacy_thumbnails = [item["ruid"] for item in legacy["files"] if item["file"] == "thumbnail.png"]
                self.assertEqual(spec.hullRuid, legacy_thumbnails[0])
        self.assertEqual(len(mast_ruids), len(fleet_ids))
        self.assertEqual(len(stern_ruids), len(fleet_ids))

    def test_all_fifty_six_sail_frames_keep_manifest_source_bytes_and_ruids(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("Vector2=function(x,y) return {x=x,y=y} end; component={}; catalog=setmetatable({}, {__index=component})")
        for name in ("MakeLayerRegistration", "FinalizeSharedGeometry", "Get"):
            lua.execute(extract_method(self.catalog_source, name))
        catalog = lua.globals().catalog
        fleet_ids = ("small_sampan", "forest", "red", "gear", "merchant", "sky", "maple", "lith", "ereve", "rien", "leafre", "edelstein", "herbtown", "aqua")
        verified_frames = 0
        for ship_id in fleet_ids:
            root = ROOT / "Assets/Ships/Layers/FleetV2" / ship_id
            manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
            current_sails = manifest["currentSails"]
            self.assertEqual(len(current_sails), 4, ship_id)
            spec = catalog.Get(catalog, ship_id)
            sail_layer = next(spec.layers["items"][i] for i in range(1, len(spec.layers["items"]) + 1) if spec.layers["items"][i].role == "sail")
            self.assertEqual(len(sail_layer.frames), 4, ship_id)
            for index, source in enumerate(current_sails, start=1):
                self.assertEqual(sail_layer.frames[index], source["ruid"], f"{ship_id} frame {index}")
                actual_sha = hashlib.sha256((root / source["file"]).read_bytes()).hexdigest()
                self.assertEqual(actual_sha, source["sha256"], f"{ship_id} source changed: {source['file']}")
                verified_frames += 1
        self.assertEqual(verified_frames, 56)

    def test_all_stern_native_fits_map_deck_engine_and_floor_anchors(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("Vector2=function(x,y) return {x=x,y=y} end; component={}; catalog=setmetatable({}, {__index=component})")
        for name in ("MakeLayerRegistration", "FinalizeSharedGeometry", "Get"):
            lua.execute(extract_method(self.catalog_source, name))
        catalog = lua.globals().catalog
        fit_data = json.loads((HULL_FIXTURES / "rear-native-fits.json").read_text(encoding="utf-8"))
        target = fit_data["target"]
        canvas_w, canvas_h = 1792, 1088
        target_w, target_h = target["size"]
        fleet_ids = ("small_sampan", "forest", "red", "gear", "merchant", "sky", "maple", "lith", "ereve", "rien", "leafre", "edelstein", "herbtown", "aqua")
        for ship_id in fleet_ids:
            spec = catalog.Get(catalog, ship_id)
            stern = next(spec.layers["items"][i] for i in range(1, len(spec.layers["items"]) + 1) if spec.layers["items"][i].role == "stern")
            anchors = fit_data["fits"][ship_id]["sourceAnchors"]
            width, height = anchors["size"]

            def mapped(x, y):
                px = canvas_w / 2 + (x - width / 2) * canvas_w / width * stern.registrationScale.x + stern.registrationOffset.x * 100
                py = y / height * canvas_h * stern.registrationScale.y - stern.registrationOffset.y * 100
                return px, py

            points = {
                "leftDeck": (anchors["leftDeck"], anchors["engineCenterY"]),
                "engineRight": (anchors["engineRight"], anchors["engineCenterY"]),
                "engineCenter": ((anchors["leftDeck"] + anchors["engineRight"]) / 2, anchors["engineCenterY"]),
                "floorBottom": (500, anchors["floorBottom"]),
            }
            expected = {
                "leftDeck": (target["leftDeck"] * canvas_w / target_w, target["engineCenterY"] * canvas_h / target_h),
                "engineRight": (target["engineRight"] * canvas_w / target_w, target["engineCenterY"] * canvas_h / target_h),
                "engineCenter": (((target["leftDeck"] + target["engineRight"]) / 2) * canvas_w / target_w, target["engineCenterY"] * canvas_h / target_h),
                "floorBottom": (500 * canvas_w / target_w, target["floorBottom"] * canvas_h / target_h),
            }
            for name, (source_x, source_y) in points.items():
                actual_x, actual_y = mapped(source_x, source_y)
                expected_x, expected_y = expected[name]
                if name != "floorBottom":
                    self.assertAlmostEqual(actual_x, expected_x, delta=0.01, msg=f"{ship_id} {name} x")
                self.assertAlmostEqual(actual_y, expected_y, delta=0.01, msg=f"{ship_id} {name} y")

    def test_shared_bow_registration_maps_each_alpha128_bbox_to_canonical_bounds(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("Vector2=function(x,y) return {x=x,y=y} end; component={}; catalog=setmetatable({}, {__index=component})")
        for name in ("MakeLayerRegistration", "FinalizeSharedGeometry", "Get"):
            lua.execute(extract_method(self.catalog_source, name))
        catalog = lua.globals().catalog
        # Exact alpha>=128 bounding boxes of current FleetV2 bow PNGs; half-open x1/y1.
        source_bounds = {
            "small_sampan": (1608, 978, 19, 491, 1393, 920),
            "forest": (1572, 1001, 29, 508, 1089, 856),
            "red": (1572, 1001, 30, 509, 1085, 855),
            "gear": (1571, 1001, 29, 507, 1085, 855),
            "merchant": (1572, 1001, 29, 507, 1088, 856),
            "sky": (1571, 1001, 29, 508, 1087, 854),
            "maple": (1570, 1001, 28, 506, 1081, 855),
            "lith": (1572, 1001, 29, 508, 1084, 854),
            "ereve": (1572, 1001, 29, 509, 1085, 854),
            "rien": (1572, 1001, 29, 509, 1085, 854),
            "leafre": (1572, 1001, 26, 506, 1090, 857),
            "edelstein": (1571, 1001, 27, 506, 1089, 856),
            "herbtown": (1571, 1001, 29, 508, 1087, 855),
            "aqua": (1572, 1001, 29, 508, 1089, 855),
        }
        target = (28.123, 531.447, 1253.043, 970.528)
        cw, ch = 1792, 1088
        for ship_id, (width, height, x0, y0, x1, y1) in source_bounds.items():
            spec = catalog.Get(catalog, ship_id)
            bow = next(spec.layers["items"][i] for i in range(1, len(spec.layers["items"]) + 1) if spec.layers["items"][i].role == "bow")
            left = cw / 2 + (x0 - width / 2) * cw / width * bow.registrationScale.x + bow.registrationOffset.x * 100
            right = cw / 2 + (x1 - width / 2) * cw / width * bow.registrationScale.x + bow.registrationOffset.x * 100
            top = y0 / height * ch * bow.registrationScale.y - bow.registrationOffset.y * 100
            bottom = y1 / height * ch * bow.registrationScale.y - bow.registrationOffset.y * 100
            for actual, expected in zip((left, top, right, bottom), target):
                self.assertAlmostEqual(actual, expected, places=3, msg=ship_id)

    def test_shared_platform_registration_maps_anchor_and_alpha_width(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("Vector2=function(x,y) return {x=x,y=y} end; Vector3=function(x,y,z) return {x=x,y=y,z=z} end; component={}; catalog=setmetatable({}, {__index=component})")
        for name in ("MakeLayerRegistration", "FinalizeSharedGeometry", "Get"):
            lua.execute(extract_method(self.catalog_source, name))
        lua.execute(extract_method(self.catalog_source, "GetTurretRootLocalPosition"))
        spec = lua.globals().catalog.Get(lua.globals().catalog, "small_sampan")
        platform = next(spec.layers["items"][i] for i in range(1, len(spec.layers["items"]) + 1) if spec.layers["items"][i].role == "platform")
        # Exact alpha>=128 source bounds for SharedHullV3/platform-v2.png, half-open.
        width, height, x0, y0, x1, y1 = 1710, 920, 73, 274, 1637, 834
        scale = platform.registrationScale.x
        actual_width = (x1 - x0) * 1792 / width * scale
        self.assertAlmostEqual(actual_width, 330, places=3)
        anchor_x, anchor_y = 850, 418
        x = 1792 / 2 + (anchor_x - width / 2) * 1792 / width * scale + platform.registrationOffset.x * 100
        y = anchor_y / height * 1088 * platform.registrationScale.y - platform.registrationOffset.y * 100
        self.assertAlmostEqual(x, 266.35, places=3)
        self.assertAlmostEqual(y, 667.48, places=3)
        platform_world_x, platform_world_y = (x - 1792 / 2) / 100, (1088 / 2 - y) / 100
        contact_world_x = (spec.deckContactPx.x - spec.deckContactCanvasPixels.x / 2) / 100
        contact_world_y = (spec.deckContactCanvasPixels.y / 2 - spec.deckContactPx.y) / 100
        self.assertAlmostEqual(platform_world_x, contact_world_x, places=7)
        self.assertAlmostEqual(platform_world_y, contact_world_y, places=7)
        foot = lua.globals().Vector3(1.0, -3.73, 0)
        turret_root = lua.globals().catalog.GetTurretRootLocalPosition(lua.globals().catalog, spec, foot, False)
        self.assertAlmostEqual(turret_root.x + foot.x * spec.turretScale, platform_world_x, places=7)
        self.assertAlmostEqual(turret_root.y + foot.y * spec.turretScale, platform_world_y, places=7)

    def test_catalog_bow_order_sits_above_local_avatar_and_mast(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            Vector2=function(x,y) return {x=x,y=y} end
            isvalid=function(v) return v~=nil and v.valid~=false end
            component={}
            catalog=setmetatable({}, {__index=component})
            map={}
            avatar={valid=true,SortingLayer="Map",OrderInLayer=3}
            _UserService={LocalPlayer={CurrentMap=map,AvatarRendererComponent=avatar}}
            client=setmetatable({_T={},Entity={CurrentMap=map},localViewsActive=true},{__index=component})
            function client:IsBattleDeckMap() return true end
            function client:GetMapSortingLayer() return "Map" end
            function client:RestoreLocalAvatarSorting() end
        """)
        for name in ("MakeLayerRegistration", "FinalizeSharedGeometry", "Get"):
            lua.execute(extract_method(self.catalog_source, name))
        lua.execute(extract_method(self.visual_source, "SyncLocalAvatarSorting"))
        client, catalog = lua.globals().client, lua.globals().catalog
        client.SyncLocalAvatarSorting(client)
        self.assertEqual(lua.globals().avatar.OrderInLayer, 4)
        spec = catalog.Get(catalog, "small_sampan")
        items = spec.layers["items"]
        by_role = {items[i].role: items[i] for i in range(1, len(items) + 1)}
        self.assertGreater(by_role["bow"].order, lua.globals().avatar.OrderInLayer)
        self.assertEqual((by_role["bow"].order, by_role["mast"].order, by_role["sail"].order), (5, 3, 2))

    def test_regional_mast_assets_keep_manifest_ruids_and_fit_shared_landmarks(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("Vector2=function(x,y) return {x=x,y=y} end; component={}; catalog=setmetatable({}, {__index=component})")
        for name in ("MakeLayerRegistration", "FinalizeSharedGeometry", "Get"):
            lua.execute(extract_method(self.catalog_source, name))
        catalog = lua.globals().catalog
        landmarks = json.loads((HULL_FIXTURES / "mast-landmarks.json").read_text(encoding="utf-8"))
        semantic_names = ("foreShaftCenter", "mainShaftCenter", "foreFootBottom", "mainFootBottom", "mainMastTop")
        fleet_ids = ("small_sampan", "forest", "red", "gear", "merchant", "sky", "maple", "lith", "ereve", "rien", "leafre", "edelstein", "herbtown", "aqua")
        canvas_w, canvas_h = 1792, 1088
        t0 = landmarks["ships"]["small_sampan"]
        t0_manifest = json.loads((ROOT / "Assets/Ships/Layers/FleetV2/small_sampan/manifest.json").read_text(encoding="utf-8"))
        t0_w, t0_h = t0_manifest["currentMast"]["width"], t0_manifest["currentMast"]["height"]
        t0_spec = catalog.Get(catalog, "small_sampan")
        t0_mast = next(t0_spec.layers["items"][i] for i in range(1, len(t0_spec.layers["items"]) + 1) if t0_spec.layers["items"][i].role == "mast")

        def to_canonical(point, width, height, scale, offset):
            px = canvas_w / 2 + (point["x"] - width / 2) * canvas_w / width * scale.x + offset.x * 100
            py = point["y"] / height * canvas_h * scale.y - offset.y * 100
            return px, py

        for ship_id in fleet_ids:
            spec = catalog.Get(catalog, ship_id)
            mast = next(spec.layers["items"][i] for i in range(1, len(spec.layers["items"]) + 1) if spec.layers["items"][i].role == "mast")
            manifest = json.loads((ROOT / f"Assets/Ships/Layers/FleetV2/{ship_id}/manifest.json").read_text(encoding="utf-8"))
            evidence = landmarks["ships"][ship_id]
            affine = evidence["sourcePixelToT0Affine"]
            self.assertEqual(mast.ruid, manifest["currentMast"]["ruid"], ship_id)
            self.assertEqual(mast.ruid, evidence["currentMast"]["ruid"], ship_id)
            self.assertIsNone(mast.frames, ship_id)
            image_w = manifest["currentMast"]["width"]
            image_h = manifest["currentMast"]["height"]
            self.assertEqual((image_w, image_h), (evidence["currentMast"]["width"], evidence["currentMast"]["height"]), ship_id)
            sx, sy, tx, ty = affine["sx"], affine["sy"], affine["tx"], affine["ty"]
            for semantic_name in semantic_names:
                point = evidence["landmarksPx"][semantic_name]
                target_source = {"x": sx * point["x"] + tx, "y": sy * point["y"] + ty}
                target_x, target_y = to_canonical(target_source, t0_w, t0_h, t0_mast.registrationScale, t0_mast.registrationOffset)
                canvas_x, canvas_y = to_canonical(point, image_w, image_h, mast.registrationScale, mast.registrationOffset)
                if semantic_name.endswith("FootBottom"):
                    self.assertLessEqual(((canvas_x - target_x) ** 2 + (canvas_y - target_y) ** 2) ** 0.5, 1.2, f"{ship_id} {semantic_name}")
                else:
                    self.assertAlmostEqual(canvas_x, target_x, delta=0.01, msg=f"{ship_id} {semantic_name} x")
                    self.assertAlmostEqual(canvas_y, target_y, delta=0.01, msg=f"{ship_id} {semantic_name} y")


    def test_deck_contact_helper_places_measured_mount_feet_on_canonical_contact(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            component={}
            catalog=setmetatable({}, {__index=component})
        """)
        lua.execute(extract_method(self.catalog_source, "GetTurretRootLocalPosition"))
        catalog = lua.globals().catalog
        spec = lua.table_from({
            "deckContactPx": lua.globals().Vector2(301, 656.4),
            "deckContactCanvasPixels": lua.globals().Vector2(1792, 1088),
            "turretScale": 0.38,
        })
        foot = lua.globals().Vector3(1.0, -3.73, 0)
        root = catalog.GetTurretRootLocalPosition(catalog, spec, foot, False)
        self.assertAlmostEqual(root.x + foot.x * 0.38, (301 - 896) / 100, places=7)
        self.assertAlmostEqual(root.y + foot.y * 0.38, (1088 * 0.5 - 656.4) / 100, places=7)
        mirrored = catalog.GetTurretRootLocalPosition(catalog, spec, foot, True)
        self.assertAlmostEqual(mirrored.x + foot.x * 0.38, (896 - 301) / 100, places=7)
        self.assertAlmostEqual(mirrored.y + foot.y * 0.38, root.y + foot.y * 0.38, places=7)

        visual_source = (ROOT / "RootDesk/MyDesk/ShipVisual/GVShipVisualClient.mlua").read_text(encoding="utf-8")
        range_source = (ROOT / "RootDesk/MyDesk/Combat/GVCannonTestRange.mlua").read_text(encoding="utf-8")
        self.assertIn("GetTurretRootLocalPosition(definition, footLocal, self:GetMapFlipX())", visual_source)
        self.assertIn("GetTurretRootLocalPosition(spec, footLocal, false)", range_source)

    def test_foreground_lookup_uses_catalog_without_stale_renderer_literals(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            component={}
            _GVCannonShipCatalog={Get=function(self,id)
                if id=="forest" then return {foregroundRuid="current-front-forest"} end
                return nil
            end}
            client=setmetatable({}, {__index=component})
        """)
        lua.execute(extract_method(self.visual_source, "GetForegroundRuid"))
        client = lua.globals().client
        self.assertEqual(client.GetForegroundRuid(client, "forest"), "current-front-forest")
        self.assertEqual(client.GetForegroundRuid(client, "missing"), "")

    def test_layered_hull_visual_offset_stays_at_approved_canonical_anchor(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
            Vector2=function(x,y) return {x=x,y=y} end
            isvalid=function(v) return v~=nil and v.valid~=false end
            component={}
            _GVCannonShipCatalog={Get=function(self,id)
                if id=="forest" or id=="gear" then return {layers={rear={frames={"a","b","c","d"}}}} end
                return nil
            end}
            client=setmetatable({}, {__index=component})
        """)
        lua.execute(extract_method(self.visual_source, "GetHullVisualOffset"))
        client = lua.globals().client
        for ship_id in ("forest", "gear"):
            offset = client.GetHullVisualOffset(client, ship_id)
            self.assertEqual((offset.x, offset.y), (0, 0))
        legacy_offset = client.GetHullVisualOffset(client, "unmigrated")
        self.assertEqual((legacy_offset.x, legacy_offset.y), (0, 0.366))


if __name__ == "__main__":
    unittest.main(verbosity=2)
