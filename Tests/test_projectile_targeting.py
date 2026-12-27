"""混編空戰投射物與敵人視覺回歸：以 Lupa 執行正式 mLua 方法。"""
import re
import unittest
from pathlib import Path

from lupa import LuaRuntime


ROOT = Path(__file__).resolve().parents[1]
VISUAL = ROOT / "RootDesk/MyDesk/ShipVisual/GVShipVisualClient.mlua"
HULL_ANIMATION = ROOT / "RootDesk/MyDesk/ShipVisual/GVShipHullAnimation.mlua"
TURRET = ROOT / "RootDesk/MyDesk/Combat/GVCannonTurret.mlua"
RANGE = ROOT / "RootDesk/MyDesk/Combat/GVCannonTestRange.mlua"
STATE = ROOT / "RootDesk/MyDesk/GreatVoyageVoyageState.mlua"
ENCOUNTER_DATA = ROOT / "RootDesk/MyDesk/Combat/GreatVoyageEncounterData.mlua"


def bind(lua, target, path, names):
    source = path.read_text(encoding="utf-8")
    for name in names:
        match = re.search(
            r"\tmethod\s+[^\n]+\s+" + name + r"\(([^\n]*)\)\s*\n([\s\S]*?)\n\tend",
            source,
        )
        if not match:
            raise AssertionError(f"正式 mLua 找不到方法：{name}")
        params = [part.strip().split()[-1] for part in match[1].split(",") if part.strip()]
        args = ",".join(params)
        lua.execute(f"{target}.{name}=function(self{',' if args else ''}{args})\n{match[2]}\nend")


METHODS = [
    "GetBattleRoamPosition", "GetBattleSafeRoamRect", "GetBattleShipWorldBounds", "EnsureBattleTestViewport", "GetCannonAimTarget", "GetBattleTargetCenter", "GetBattleEnemyCenter", "GetBattleMissEndPosition", "GetBattleMissTextPosition",
    "GetBattlePlayerShot", "UpdateBattleVisuals", "UpdateBattleWaveViews",
    "BattleWorldToLocal", "GetProjectileRotation", "CompletePlayerShotVisual",
    "ReleaseBattleVisuals", "ShowBattleDamageNumber", "UpdateBattleDamageNumbers", "ReleaseCannonTurret", "ReleaseShipDetails", "ReleaseShipLayerViews", "SyncLocalAvatarSorting", "RestoreLocalAvatarSorting", "ReleaseLocalViews",
    "IsBattleTestMap", "IsBattleDeckMap", "GetBattleSnapshot", "GetBattleWave", "EnsureCannonTurret", "SyncCannonTurret",
    "PreloadBattleMonsterHitAnimations", "StartBattleHitPose", "UpdateBattleHitPoses",
]


def visual_runtime():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        log=function(...) end
        log_warning=function(...) end
        _CameraService={TransitionBlendTime=2}
        Vector2=function(x,y) return {x=x or 0,y=y or 0} end
        Vector3=function(x,y,z) return {x=x or 0,y=y or 0,z=z or 0} end
        Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
        isvalid=function(value) return value ~= nil and value.valid ~= false end
        function entity(position)
            local transform={Position=position or Vector3(0,0,0),Rotation=Vector3(0,0,0),Scale=Vector3(1,1,1)}
            setmetatable(transform,{__index=function(self,key)
                if key=="WorldPosition" then return rawget(self,"ActualWorldPosition") or self.Position end
                if key=="ToWorldPoint" then return function(owner,p) return Vector3(owner.Position.x+p.x*owner.Scale.x,owner.Position.y+p.y*owner.Scale.y,owner.Position.z+p.z*owner.Scale.z) end end
            end})
            local rendererValues={Enable=false,SpriteRUIDWrites=0}
            local renderer=setmetatable({},{
                __index=function(self,key) return rendererValues[key] end,
                __newindex=function(self,key,value)
                    if key=="SpriteRUID" then rendererValues.SpriteRUIDWrites=rendererValues.SpriteRUIDWrites+1 end
                    rendererValues[key]=value
                end})
            local e={valid=true,destroyCount=0,TransformComponent=transform,SpriteRendererComponent=renderer}
            function e:Destroy() self.destroyCount=self.destroyCount+1; self.valid=false end
            function e:AddComponent(name) if name=="DamageSkinComponent" then self.DamageSkinComponent={} end end
            return e
        end
        map={Name="map_airship_deck",TransformComponent={
            ToLocalPoint=function(self,p) return Vector3(p.x,p.y,p.z) end,
            ToWorldPoint=function(self,p) return Vector3(p.x,p.y,p.z) end}}
        map_battle_test={Name="map_battle_test",TransformComponent=map.TransformComponent}
        map_port={Name="map_ludus_port",TransformComponent=map.TransformComponent}
        local player={valid=true,CurrentMap=map}
        _UserService={LocalPlayer=player}
        _GreatVoyageAdventureController={_T={airWave=nil},clientAirBattle=nil}
        _GVBattleTestService={clientShip=nil,clientAirBattle=nil,clientWave=nil}
        _GreatVoyageEncounterData={definitions={
            target={hitAnimationRuid="hit1-target"},
            primary={hitAnimationRuid="hit1-primary"},
            other={hitAnimationRuid="hit1-other"}}}
        _GreatVoyageEncounterData.GetProjectileSpeed=function(self) return 12 end
        _GreatVoyageEncounterData.GetProjectileFlightSeconds=function(self,sx,sy,ex,ey) local dx,dy=ex-sx,ey-sy; return math.sqrt(dx*dx+dy*dy)/12 end
        _GreatVoyageEncounterData.GetBattleProjectionPosition=function(self,uid,elapsed) local phase=uid or 1; local x=0.24+math.sin(elapsed*(0.48+(phase%5)*0.06)+phase*2.399)*0.10+math.sin(elapsed*1.13+phase*0.71)*0.035; local y=0.50+math.sin(elapsed*(0.37+(phase%7)*0.04)+phase*1.618)*0.17+math.sin(elapsed*0.91+phase*0.37)*0.055; return Vector2(-9.6+19.2*x,-5.4+10.8*y) end
        _GreatVoyageEncounterData.GetMonsterById=function(self,id) return self.definitions[id] end
        _GreatVoyageEncounterData.GetAllMonsters=function(self)
            return {{enabled=true,packId="target"},{enabled=true,packId="primary"},{enabled=false,packId="other"}}
        end
        _UILogic={ScreenWidth=1920,ScreenHeight=1080,
            ScreenToWorldPosition=function(self,p) return Vector3(p.x/100,p.y/100,0) end}
        _UtilLogic={ElapsedSeconds=0}
        _ResourceService={calls={},PreloadAsync=function(self,ids,callback)
            table.insert(self.calls,{ids=ids,callback=callback})
        end}
        PreloadResultStatus={Success="Success",Failure="Failure"}
        _SpawnService={spawned={},SpawnByModelId=function(self,id,name,pos,parent)
            local e=entity(pos); e.Name=name; table.insert(self.spawned,e); return e
        end}
        _EffectService={PlayEffect=function() return 0 end,RemoveEffect=function() end}
        DamageSkinTweenType={Default="TweenDefault"}
        DamageSkinTextType={Miss="MissEnum"}
        LitMode={Default="LitDefault"}
        _DamageSkinService={calls={},textCalls={}}
        _DamageSkinService.Play=function(self,...) table.insert(self.calls,{...}) end
        _DamageSkinService.PlayTextDamage=function(self,...) table.insert(self.textCalls,{...}) end
        TestVisual={
            _T={},Entity={CurrentMap=map,TransformComponent={WorldPosition=Vector3(0,0,0)}},
            overlayModelId="overlay",impactAnimationRuid="impact",cannonAnimationRuid="cannon",
            cannonSpriteFacingOffset=180,enemyShotSpriteFacingOffset=180,
            shotFlightSeconds=1,lastPlayerShotSequence=0,lastEnemyShotSequence=0,
            shotElapsed=1,enemyShotElapsed=1,battleVisualElapsed=0,enemyHitFlashRemaining=0,
            appliedBattleId="",lastEnemyHp=-1}
        TestVisual.localHullView=entity(Vector3(-3,-1,0))
        TestVisual.localHullView.SpriteRendererComponent.SpriteRUID="test-hull"
        TestVisual._T.shipHullSprite={IsLoadComplete=true,Width=400,Height=300,PivotPixel=Vector2(200,150),PixelPerUnit=100}
        TestVisual.GetBattleMuzzlePosition=function(self) return self._Test.muzzle end
        TestVisual.GetBattleEnemyPosition=function(self) return Vector3(0,0,0) end
        TestVisual.GetBattleShipPosition=function(self) return Vector3(-3,-1,0) end
        TestVisual.GetMapSortingLayer=function(self) return "MapLayer6" end
        TestVisual.LoadBattleEnemyCenter=function(self,ruid)
            if self._T.enemyCenterCache == nil then self._T.enemyCenterCache={} end
            if self._T.enemyCenterReady == nil then self._T.enemyCenterReady={} end
            if self._T.enemyRouteRadius == nil then self._T.enemyRouteRadius={} end
            self._T.enemyCenterCache[ruid]=self._T.enemyCenterCache[ruid] or Vector2(0,0)
            self._T.enemyRouteRadius[ruid]=self._T.enemyRouteRadius[ruid] or 0.75
            self._T.enemyCenterReady[ruid]=true
        end
        TestVisual.ShowBattleImpact=function(self,position)
            if self._T.impacts == nil then self._T.impacts={} end
            table.insert(self._T.impacts,Vector3(position.x,position.y,position.z))
        end
    """)
    bind(lua, "TestVisual", VISUAL, METHODS)
    bind(lua, "_GreatVoyageEncounterData", ENCOUNTER_DATA, ["GetMonsterHitAnimationRuid"])
    return lua, lua.globals().TestVisual


def shot_fixture(lua, visual, *, target_uid=2, target_ruid="ruid-target", elapsed=0, flight=1, with_meta=True, muzzle=(1, 2)):
    lua.globals()._UtilLogic.ElapsedSeconds = 10
    visual._Test = lua.table(muzzle=lua.eval(f"Vector3({muzzle[0]},{muzzle[1]},0)"))
    battle, wave = lua.execute("""
        local battle={id="mixed",phase="active",enemyId="primary",enemyHp=10,
            enemyShotSequence=0,playerShotSequence=1,flightSeconds=1}
        local enemies={
            {uid=1,id="primary",animationRuid="ruid-primary",hp=10},
            {uid=2,id="target",animationRuid="ruid-target",hp=10},
            {uid=3,id="other",animationRuid="ruid-other",hp=10}}
        local wave={id="mixed",receivedAt=10,enemies=enemies}
        _GreatVoyageAdventureController.clientAirBattle=battle
        _GreatVoyageAdventureController._T.airWave=wave
        return battle,wave
    """)
    if with_meta:
        wave.enemies.playerShot = lua.table(
            sequence=1, targetUid=target_uid, targetId="target", animationRuid=target_ruid,
            elapsed=elapsed, flightSeconds=flight,
        )
    return battle, wave


def assert_vec(test, actual, expected, places=7):
    test.assertAlmostEqual(actual.x, expected.x, places=places)
    test.assertAlmostEqual(actual.y, expected.y, places=places)


def bind_cannon_controller(lua):
    lua.execute("CannonController={}")
    bind(lua, "CannonController", TURRET, ["SetMountFacing", "UpdateBaseFootLocal"])


def bind_hull_animation(lua):
    lua.execute("HullAnimation={}")
    bind(lua, "HullAnimation", HULL_ANIMATION, [
        "Configure", "ConfigureLayers", "OnPreloadComplete", "CompleteLayerPreload",
        "FallbackToCanonical", "SetVisible", "ApplyVisibility", "IsGenerationCurrent",
        "SyncLayerVisuals", "SyncFrameVisual", "OnUpdate", "OnEndPlay",
    ])


def bind_cannon_range(lua):
    lua.execute("CannonRange={}")
    bind(lua, "CannonRange", RANGE, [
        "StartRange", "SelectShip", "ConfigureShipHullFrames", "ApplyShipHullFrameVisibility",
        "SyncLegacyShipDetails", "HasValidHullFrames", "IsFullHullAnimationReady", "ReleaseShipLayerViews", "ReleaseRange",
    ])


class BattleRouteAvoidanceTests(unittest.TestCase):
    def test_route_uses_actual_hull_bounds_and_stays_clear_over_time(self):
        lua, visual = visual_runtime()
        visual._T.roamBounds = lua.table(x=-10, y=-5, width=20, height=10)
        hull = visual.GetBattleShipWorldBounds(visual)
        self.assertAlmostEqual(hull.minX, -5)
        self.assertAlmostEqual(hull.maxX, -1)
        self.assertAlmostEqual(hull.minY, -2.5)
        self.assertAlmostEqual(hull.maxY, 0.5)
        route = visual.GetBattleSafeRoamRect(visual, visual._T.roamBounds, "ruid-target")
        self.assertEqual(route.priority, 1)

        for uid in range(1, 9):
            for step in range(101):
                position = visual.GetBattleRoamPosition(visual, uid, step * 0.2, "ruid-target")
                radius = 0.75
                self.assertGreaterEqual(position.x - radius, -10 - 1e-7)
                self.assertLessEqual(position.x + radius, 10 + 1e-7)
                self.assertGreaterEqual(position.y - radius, -5 - 1e-7)
                self.assertLessEqual(position.y + radius, 5 + 1e-7)
                outside_hull = (
                    position.x + radius <= hull.minX + 1e-7
                    or position.x - radius >= hull.maxX - 1e-7
                    or position.y + radius <= hull.minY + 1e-7
                    or position.y - radius >= hull.maxY - 1e-7
                )
                self.assertTrue(outside_hull, (uid, step, position.x, position.y))

    def test_forecast_and_visible_anchor_share_the_same_clear_route(self):
        lua, visual = visual_runtime()
        visual._T.roamBounds = lua.table(x=-10, y=-5, width=20, height=10)
        for uid in (1, 4, 7):
            for elapsed in (0, 3.25, 18):
                anchor = visual.GetBattleRoamPosition(visual, uid, elapsed, "ruid-target")
                forecast = visual.GetBattleTargetCenter(visual, uid, "ruid-target", elapsed)
                expected = visual.GetBattleEnemyCenter(visual, anchor, "ruid-target")
                assert_vec(self, forecast, expected)
                self.assertLessEqual(anchor.x + 0.75, -5 + 1e-7)

    def test_route_falls_back_below_hull_when_left_corridor_is_blocked(self):
        lua, visual = visual_runtime()
        visual._T.roamBounds = lua.table(x=-10, y=-5, width=20, height=10)
        visual.localHullView.TransformComponent.Position = lua.eval("Vector3(-3,5,0)")
        visual._T.shipHullSprite = lua.table(
            IsLoadComplete=True, Width=1600, Height=100,
            PivotPixel=lua.eval("Vector2(800,50)"), PixelPerUnit=100,
        )
        hull = visual.GetBattleShipWorldBounds(visual)
        route = visual.GetBattleSafeRoamRect(visual, visual._T.roamBounds, "ruid-target")
        self.assertEqual(route.priority, 2)
        self.assertLessEqual(route.y + route.height, hull.minY - 0.75 + 1e-7)
        for uid in (1, 2, 3):
            for step in range(30):
                position = visual.GetBattleRoamPosition(visual, uid, step * 0.3, "ruid-target")
                self.assertLessEqual(position.y + 0.75, hull.minY + 1e-7)

    def test_oversized_enemy_uses_outside_hull_fallback(self):
        lua, visual = visual_runtime()
        visual._T.roamBounds = lua.table(x=-10, y=-5, width=20, height=10)
        visual._T.enemyRouteRadius = lua.table_from({"huge": 6})
        hull = visual.GetBattleShipWorldBounds(visual)
        route = visual.GetBattleSafeRoamRect(visual, visual._T.roamBounds, "huge")
        self.assertEqual(route.priority, 5)
        for uid in (1, 2, 3):
            for step in range(20):
                position = visual.GetBattleRoamPosition(visual, uid, step * 0.4, "huge")
                self.assertLessEqual(position.x + 6, hull.minX + 1e-7)

    def test_missing_hull_metadata_blocks_new_launch_but_advances_existing_shot(self):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual)
        visual.appliedBattleId = "mixed"
        visual.localBattleShot = lua.globals().entity(lua.eval("Vector3(0,0,0)"))
        visual.localEnemyShot = lua.globals().entity(lua.eval("Vector3(0,0,0)"))
        visual._T.shipHullSprite = None
        visual._T.playerShotVisuals = lua.table_from([lua.table_from({
            "sequence": 5, "targetUid": 2, "targetRuid": "ruid-target", "hit": True,
            "damage": 2, "critical": False, "start": lua.eval("Vector2(0,0)"),
            "target": lua.eval("Vector2(12,0)"), "elapsed": 1, "flightSeconds": 4,
            "impactTime": 4, "rotation": 0, "view": lua.globals().entity(lua.eval("Vector3(0,0,0)")),
        })])
        visual.lastPlayerShotSequence = 0

        visual.UpdateBattleVisuals(visual, 0.5)

        self.assertEqual(visual.lastPlayerShotSequence, 0)
        self.assertEqual(len(visual._T.playerShotVisuals), 1)
        self.assertAlmostEqual(visual._T.playerShotVisuals[1].elapsed, 1.5)
        self.assertLess(visual._T.playerShotVisuals[1].elapsed, visual._T.playerShotVisuals[1].flightSeconds)


class ProjectileSpeedTests(unittest.TestCase):
    def test_shared_speed_yields_distance_based_flight_time_and_zero_distance_is_safe(self):
        lua, _ = visual_runtime()
        data = lua.globals()._GreatVoyageEncounterData
        self.assertEqual(data.GetProjectileSpeed(data), 12)
        self.assertAlmostEqual(data.GetProjectileFlightSeconds(data, 0, 0, 3, 4), 5 / 12)
        self.assertAlmostEqual(data.GetProjectileFlightSeconds(data, 0, 0, 30, 40), 50 / 12)
        self.assertEqual(data.GetProjectileFlightSeconds(data, 2, -1, 2, -1), 0)

    def test_local_projectile_advances_same_world_distance_for_near_and_far_endpoints(self):
        traveled = []
        for endpoint, expected_flight in (((3, 2), 2 / 12), ((10, 2), 9 / 12)):
            lua, visual = visual_runtime()
            _, _ = shot_fixture(lua, visual, elapsed=0.9, flight=0.01, muzzle=(1, 2))
            visual.GetBattleTargetCenter = lua.eval(
                "function(self,uid,ruid,time) return Vector3(self._Test.endpoint.x,self._Test.endpoint.y,0) end"
            )
            visual._Test.endpoint = lua.eval("Vector2("+str(endpoint[0])+","+str(endpoint[1])+")")
            visual.UpdateBattleVisuals(visual, 0.01)
            self.assertAlmostEqual(visual.shotFlightSeconds, expected_flight, places=7)
            visual.UpdateBattleVisuals(visual, 0.05)
            start = visual._T.playerShotStartPosition
            position = visual.localBattleShot.TransformComponent.Position
            dx, dy = position.x-start.x, position.y-start.y
            traveled.append((dx*dx+dy*dy)**0.5)
        self.assertAlmostEqual(traveled[0], 0.6, places=7)
        self.assertAlmostEqual(traveled[1], 0.6, places=7)


class BattleTestSourceIsolationTests(unittest.TestCase):
    def test_test_map_reads_sandbox_snapshot_and_wave_but_formal_and_port_keep_voyage_data(self):
        lua, visual = visual_runtime()
        sandbox_ship = lua.table(id="sandbox-ship", hull=120)
        sandbox_battle = lua.table(id="sandbox-battle", phase="active")
        sandbox_wave = lua.table(id="sandbox-wave", enemies=lua.table())
        formal_battle = lua.table(id="formal-battle", phase="active")
        formal_wave = lua.table(id="formal-wave", enemies=lua.table())
        service = lua.globals()._GVBattleTestService
        controller = lua.globals()._GreatVoyageAdventureController
        service.clientShip = sandbox_ship
        service.clientAirBattle = sandbox_battle
        service.clientWave = sandbox_wave
        controller.clientAirBattle = formal_battle
        controller._T.airWave = formal_wave

        visual.Entity.CurrentMap = lua.globals().map_battle_test
        self.assertTrue(visual.IsBattleTestMap(visual))
        self.assertTrue(visual.IsBattleDeckMap(visual))
        same = lua.eval("function(a,b) return rawequal(a,b) end")
        self.assertTrue(same(visual.GetBattleSnapshot(visual), sandbox_battle))
        self.assertTrue(same(visual.GetBattleWave(visual), sandbox_wave))

        for scene, is_deck in ((lua.globals().map, True), (lua.globals().map_port, False)):
            visual.Entity.CurrentMap = scene
            self.assertFalse(visual.IsBattleTestMap(visual))
            self.assertEqual(visual.IsBattleDeckMap(visual), is_deck)
            self.assertTrue(same(visual.GetBattleSnapshot(visual), formal_battle))
            self.assertTrue(same(visual.GetBattleWave(visual), formal_wave))
        self.assertEqual(service.clientShip.id, "sandbox-ship")


class ProjectileTargetingTests(unittest.TestCase):
    def test_uid_roaming_is_independent_and_removal_does_not_reposition_survivors(self):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual)
        visual.UpdateBattleWaveViews(visual, battle, lua.globals().map)
        beta_before = visual._T.waveViews[3].TransformComponent.Position
        visual.battleVisualElapsed = 0.7
        visual.UpdateBattleWaveViews(visual, battle, lua.globals().map)
        beta_moved = visual._T.waveViews[3].TransformComponent.Position
        alpha_start = visual._T.waveViews[2].TransformComponent.Position
        wave.enemies = lua.table_from([
            lua.table(uid=1,id="primary",animationRuid="ruid-primary",hp=10),
            lua.table(uid=3,id="other",animationRuid="ruid-other",hp=10),
        ])
        visual.UpdateBattleWaveViews(visual, battle, lua.globals().map)
        beta_after = visual._T.waveViews[3].TransformComponent.Position
        assert_vec(self, beta_after, beta_moved)
        self.assertNotAlmostEqual(beta_moved.x, beta_before.x, places=6)
        self.assertNotAlmostEqual(alpha_start.x, beta_moved.x, places=5)

    def test_shot_keeps_launch_endpoint_rotation_and_straight_path_after_world_changes(self):
        for offset in ((0.2, -0.1), (-0.35, 0.25)):
            for muzzle in ((1, 2), (-2.5, 3.75)):
                with self.subTest(center_offset=offset, muzzle=muzzle):
                    lua, visual = visual_runtime()
                    battle, wave = shot_fixture(lua, visual, elapsed=0.1, flight=1, muzzle=muzzle)
                    visual._T.enemyCenterCache = lua.table_from({
                        "ruid-target": lua.eval(f"Vector2({offset[0]},{offset[1]})"),
                        "ruid-primary": lua.eval("Vector2(0.1,0.4)"),
                    })
                    visual._T.enemyCenterReady = lua.table_from({"ruid-target": True, "ruid-primary": True})
                    visual.UpdateBattleVisuals(visual, 0.05)
                    start = visual._T.playerShotStartPosition
                    endpoint = visual._T.playerShotEndPosition
                    rotation = visual._T.playerShotRotation
                    impact_time = visual._T.playerShotImpactTime
                    target_uid = visual._T.playerShotTargetUid
                    expected = visual.GetBattleTargetCenter(visual, target_uid, "ruid-target", impact_time)
                    assert_vec(self, start, lua.eval(f"Vector3({muzzle[0]},{muzzle[1]},0)"))
                    assert_vec(self, endpoint, expected)
                    # 模擬主目標、相機、中心快取及炮口在炮彈途中改變。
                    battle.enemyId = "other"
                    wave.enemies.playerShot = lua.table(sequence=1,targetUid=2,animationRuid="ruid-target",elapsed=0.3,flightSeconds=1)
                    visual._Test.muzzle = lua.eval("Vector3(99,-50,0)")
                    lua.globals()._UILogic.ScreenWidth = 1280
                    lua.globals()._UILogic.ScreenHeight = 720
                    visual._T.enemyCenterCache["ruid-target"] = lua.eval("Vector2(9,-8)")
                    for delta in (1 / 30, 1 / 60, 1 / 144, 0.2):
                        visual.UpdateBattleVisuals(visual, delta)
                        self.assertEqual(visual._T.playerShotTargetUid, 2)
                        assert_vec(self, visual._T.playerShotStartPosition, start)
                        assert_vec(self, visual._T.playerShotEndPosition, endpoint)
                        self.assertAlmostEqual(visual._T.playerShotRotation, rotation, places=7)
                        position = visual.localBattleShot.TransformComponent.Position
                        dx, dy = endpoint.x-start.x, endpoint.y-start.y
                        cross = (position.x-start.x)*dy-(position.y-start.y)*dx
                        self.assertAlmostEqual(cross, 0, places=6, msg="砲彈必須沿發射時固定線段前進")
                        self.assertGreaterEqual((position.x-start.x)*dx+(position.y-start.y)*dy, 0)

    def test_visual_miss_keeps_uid_and_line_ends_outside_sprite_without_impact(self):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual, elapsed=0.1, flight=1)
        wave.enemies.playerShot = lua.table(
            sequence=1,targetUid=2,animationRuid="ruid-target",elapsed=0.1,flightSeconds=1,hit=False
        )
        visual._T.enemyCenterCache = lua.table_from({"ruid-target": lua.eval("Vector2(0.2,-0.1)")})
        visual._T.enemyCenterReady = lua.table_from({"ruid-target": True})
        visual._T.enemyMissRadius = lua.table_from({"ruid-target": 2.5})
        visual._T.impacts = lua.table()
        lua.execute("""
            local complete=TestVisual.CompletePlayerShotVisual
            TestVisual.CompletePlayerShotVisual=function(self,target)
                if self.lastPlayerShotSequence > (self._T.lastImpactSequence or 0) then
                    self._T.completionCount=(self._T.completionCount or 0)+1
                end
                return complete(self,target)
            end
        """)
        visual.UpdateBattleVisuals(visual, 0.05)
        start = visual._T.playerShotStartPosition
        endpoint = visual._T.playerShotEndPosition
        rotation = visual._T.playerShotRotation
        uid = visual._T.playerShotTargetUid
        impact_time = visual._T.playerShotImpactTime
        center = visual.GetBattleTargetCenter(visual, uid, "ruid-target", impact_time)
        self.assertFalse(visual._T.playerShotHit)
        self.assertEqual(uid, 2)
        self.assertGreaterEqual(((endpoint.x-center.x)**2+(endpoint.y-center.y)**2)**0.5, 2.5-1e-7)
        battle.enemyId = "other"
        visual.UpdateBattleVisuals(visual, 0.4)
        position = visual.localBattleShot.TransformComponent.Position
        dx,dy=endpoint.x-start.x,endpoint.y-start.y
        self.assertAlmostEqual((position.x-start.x)*dy-(position.y-start.y)*dx,0,places=6)
        self.assertAlmostEqual(visual._T.playerShotRotation,rotation,places=7)
        visual.UpdateBattleVisuals(visual, 0.5)
        body = visual._T.waveViews[uid].TransformComponent.Position
        expected_body = visual.GetBattleRoamPosition(visual,uid,visual.battleVisualElapsed,"ruid-target")
        assert_vec(self,body,expected_body)
        self.assertEqual(visual._T.playerShotTargetUid,2)
        self.assertEqual(visual._T.lastImpactSequence,1)
        self.assertEqual(visual._T.completionCount,1)
        self.assertEqual(len(visual._T.impacts),0)
        visual.CompletePlayerShotVisual(visual,endpoint)
        self.assertEqual(visual._T.completionCount,1)
        self.assertEqual(len(visual._T.impacts),0)

    def test_missing_shot_metadata_waits_and_uses_late_original_uid(self):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual, with_meta=False)
        visual.UpdateBattleVisuals(visual, 0.05)
        self.assertEqual(visual.lastPlayerShotSequence, 0)
        self.assertIsNone(visual._T.playerShotTargetUid)
        battle.enemyId = "other"
        wave.enemies.playerShot = lua.table(
            sequence=1,targetUid=2,animationRuid="ruid-target",elapsed=0,flightSeconds=1
        )
        visual.UpdateBattleVisuals(visual, 0.05)
        self.assertEqual(visual.lastPlayerShotSequence, 1)
        self.assertEqual(visual._T.playerShotTargetUid, 2)
        self.assertEqual(visual._T.playerShotTargetRuid, "ruid-target")

    def test_late_snapshot_finishes_once_and_won_cleanup_does_not_recreate_visuals(self):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual, elapsed=0.3, flight=1)
        lua.globals()._UtilLogic.ElapsedSeconds = 11.2
        visual._T.impacts = lua.table()
        battle.phase = "won"
        visual.UpdateBattleVisuals(visual, 0.05)
        shot_view = visual.localBattleShot
        self.assertEqual(visual.lastPlayerShotSequence, 1)
        self.assertEqual(visual.shotElapsed, 0)
        self.assertEqual(visual._T.lastImpactSequence, 0)
        self.assertEqual(len(visual._T.impacts), 0)
        self.assertTrue(shot_view.valid)
        self.assertTrue(shot_view.SpriteRendererComponent.Enable)
        for _ in range(100):
            if visual._T.lastImpactSequence == 1:
                break
            visual.UpdateBattleVisuals(visual, 0.05)
        self.assertEqual(visual._T.lastImpactSequence, 1)
        self.assertEqual(len(visual._T.impacts), 1)
        self.assertTrue(shot_view.valid)
        for _ in range(30):
            if visual.appliedBattleId == "":
                break
            visual.UpdateBattleVisuals(visual, 0.05)
        self.assertEqual(visual._T.completedBattleId, "mixed")
        self.assertEqual(len(visual._T.impacts), 1)
        self.assertEqual(visual.appliedBattleId, "")
        visual.UpdateBattleVisuals(visual, 0.1)
        self.assertEqual(len(visual._T.impacts), 1)

    def test_sunk_battle_keeps_late_visual_and_hit_pose_until_projectile_arrives(self):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual, elapsed=0.9, flight=0.01)
        battle.phase = "sunk"
        visual.UpdateBattleVisuals(visual, 0.05)
        shot_view = visual.localBattleShot
        target_view = visual._T.waveViews[2]
        self.assertEqual(visual._T.lastImpactSequence, 0)
        self.assertTrue(shot_view.valid)
        self.assertTrue(shot_view.SpriteRendererComponent.Enable)
        self.assertTrue(target_view.valid)
        for _ in range(100):
            if visual._T.lastImpactSequence == 1:
                break
            visual.UpdateBattleVisuals(visual, 0.05)
        self.assertEqual(visual._T.lastImpactSequence, 1)
        self.assertIsNotNone(visual._T.hitPoses[2])
        self.assertTrue(target_view.valid)
        self.assertEqual(len(visual._T.impacts), 1)
        # Completion waits for the hit pose plus the terminal effects tail.
        for _ in range(30):
            if visual.appliedBattleId == "":
                break
            visual.UpdateBattleVisuals(visual, 0.05)
        self.assertEqual(visual.appliedBattleId, "")
        self.assertEqual(len(visual._T.impacts), 1)

    def test_complete_and_release_are_idempotent_without_alias_double_destroy(self):
        lua, visual = visual_runtime()
        visual.lastPlayerShotSequence = 7
        visual._T.lastImpactSequence = 0
        shot = lua.eval("entity(Vector3(0,0,0))")
        primary = lua.eval("entity(Vector3(0,0,0))")
        visual.localBattleShot = shot
        visual.localBattleEnemy = primary
        visual.localEnemyShot = lua.eval("entity(Vector3(0,0,0))")
        visual._T.waveViews = lua.table_from({1: primary})
        visual._T.playerShotTargetUid = 1
        target = lua.eval("Vector3(4,5,0)")
        visual.CompletePlayerShotVisual(visual, target)
        visual.CompletePlayerShotVisual(visual, target)
        self.assertEqual(len(visual._T.impacts), 1)
        visual.appliedBattleId = "mixed"
        visual.ReleaseBattleVisuals(visual)
        visual.ReleaseBattleVisuals(visual)
        self.assertEqual(primary.destroyCount, 1)
        self.assertEqual(shot.destroyCount, 1)
        self.assertEqual(visual.localBattleEnemy, None)


    def test_three_overlapping_shots_keep_independent_clocks_and_arrive_at_world_speed(self):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual, flight=0.1)
        visual._T.impacts = lua.table()
        wave.enemies.playerShot.damage = 10
        visual.GetBattleTargetCenter = lua.eval("""function(self,uid,ruid,time)
            return Vector3(1 + (uid - 1) * 12, 2, 0)
        end""")
        visual.UpdateBattleVisuals(visual, 0.1)
        starts, views = [], []
        first = visual._T.playerShotVisuals[1]
        starts.append(first.start)
        views.append(first.view)
        for sequence in (2, 3):
            wave.enemies.playerShot = lua.table(
                sequence=sequence, targetUid=sequence + 1, targetId="target",
                animationRuid="ruid-target", hit=True, damage=10 * sequence,
                flightSeconds=0.1,
            )
            battle.playerShotSequence = sequence
            visual.UpdateBattleVisuals(visual, 0.1)
            entry = visual._T.playerShotVisuals[len(visual._T.playerShotVisuals)]
            starts.append(entry.start)
            views.append(entry.view)

        self.assertEqual(len(visual._T.playerShotVisuals), 3)
        self.assertEqual(len(lua.globals()._DamageSkinService.calls), 0)
        self.assertEqual(len(visual._T.impacts), 0)

        # Distances are 12, 24 and 36 units. Speed 12 units/sec advances each
        # overlapping projectile by 1.2 units during a 0.1s update.
        before = [lua.eval("Vector3(%s,%s,%s)" % (view.TransformComponent.Position.x,view.TransformComponent.Position.y,view.TransformComponent.Position.z)) for view in views]
        visual.UpdateBattleVisuals(visual, 0.1)
        for previous, view in zip(before, views):
            position = view.TransformComponent.Position
            traveled = ((position.x-previous.x)**2+(position.y-previous.y)**2)**0.5
            self.assertAlmostEqual(traveled, 1.2, places=6)
        self.assertEqual(len(visual._T.impacts), 0)
        self.assertEqual(len(lua.globals()._DamageSkinService.calls), 0)

        for _ in range(30):
            visual.UpdateBattleVisuals(visual, 0.1)
        self.assertEqual(len(visual._T.playerShotVisuals), 0)
        self.assertEqual(visual._T.lastImpactSequence, 3)
        self.assertEqual(len(visual._T.impacts), 3)
        self.assertEqual(len(lua.globals()._DamageSkinService.calls), 3)
        for sequence in (1, 2, 3):
            self.assertTrue(visual._T.completedPlayerShotSequences[sequence])

    def test_three_enemy_projectiles_keep_independent_views_until_each_reaches_ship(self):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual)
        battle.playerShotSequence = 0
        wave.enemies.playerShot = None
        visual.GetBattleTargetCenter = lua.eval("""function(self,uid,ruid,time)
            return Vector3(-15 - (uid - 1) * 12, -1, 0)
        end""")
        visual._T.impacts = lua.table()
        visual.UpdateBattleVisuals(visual, 0.1)
        views = []
        for sequence in (1, 2, 3):
            wave.enemies.enemyShot = lua.table(sequence=sequence,sourceUid=sequence,animationRuid="ruid-target")
            battle.enemyShotSequence = sequence
            visual.UpdateBattleVisuals(visual, 0.1)
            views.append(visual._T.enemyShotVisuals[len(visual._T.enemyShotVisuals)].view)
        self.assertEqual(len(visual._T.enemyShotVisuals), 3)
        self.assertEqual(len(visual._T.impacts), 0)
        before = [lua.eval("Vector3(%s,%s,%s)" % (view.TransformComponent.Position.x,view.TransformComponent.Position.y,view.TransformComponent.Position.z)) for view in views]
        visual.UpdateBattleVisuals(visual, 0.1)
        for previous, view in zip(before, views):
            position=view.TransformComponent.Position
            traveled=((position.x-previous.x)**2+(position.y-previous.y)**2)**0.5
            self.assertAlmostEqual(traveled,1.2,places=6)
        self.assertEqual(len(visual._T.impacts),0)
        for _ in range(30): visual.UpdateBattleVisuals(visual,0.1)
        self.assertEqual(len(visual._T.enemyShotVisuals),0)
        self.assertEqual(len(visual._T.impacts),3)
        self.assertEqual(visual._T.lastEnemyShotVisualImpactSequence,3)


class DamageSkinVisualTests(unittest.TestCase):
    def test_hit_uses_server_damage_critical_and_anchor_survives_enemy_death(self):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual, elapsed=0.9, flight=1)
        shot = wave.enemies.playerShot
        shot.damage = 37
        shot.critical = True
        shot.hit = True
        visual._T.enemyCenterCache = lua.table_from({"ruid-target": lua.eval("Vector2(0.2,-0.1)")})
        visual._T.enemyCenterReady = lua.table_from({"ruid-target": True})
        lua.execute("""
            local complete=TestVisual.CompletePlayerShotVisual
            TestVisual.CompletePlayerShotVisual=function(self,target)
                if self.lastPlayerShotSequence > (self._T.lastImpactSequence or 0) then
                    self._T.completionCount=(self._T.completionCount or 0)+1
                end
                return complete(self,target)
            end
        """)
        for _ in range(100):
            if visual._T.lastImpactSequence == 1:
                break
            visual.UpdateBattleVisuals(visual, 0.05)
        self.assertEqual(visual._T.lastImpactSequence, 1)
        self.assertEqual(visual._T.completionCount, 1)
        self.assertEqual(len(visual._T.impacts), 1)
        self.assertEqual(len(lua.globals()._DamageSkinService.calls), 1)
        self.assertEqual(len(lua.globals()._DamageSkinService.textCalls), 0)
        call = lua.globals()._DamageSkinService.calls[1]
        self.assertEqual(len(call), 11)
        self.assertEqual(call[2], "3271c3e79bf04ecba9a107d55495970d")
        self.assertEqual(call[3], 0)
        self.assertEqual(call[4][1], 37)
        self.assertEqual(call[5], "TweenDefault")
        self.assertTrue(call[6])
        self.assertEqual(call[7].x, 0)
        self.assertEqual(call[7].y, 0.4)
        anchor = visual._T.damageNumbers[1].entity
        self.assertIsNotNone(anchor.DamageSkinComponent)
        anchor_position = anchor.TransformComponent.Position
        monster = visual._T.waveViews[2]
        monster.Destroy(monster)
        self.assertFalse(monster.valid)
        self.assertTrue(anchor.valid)
        assert_vec(self, anchor.TransformComponent.Position, anchor_position)
        visual.CompletePlayerShotVisual(visual, visual._T.playerShotEndPosition)
        self.assertEqual(visual._T.completionCount, 1)
        self.assertEqual(len(lua.globals()._DamageSkinService.calls), 1)

    def test_miss_uses_native_miss_text_at_live_world_center_and_legacy_damage_is_absent(self):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual, elapsed=0.9, flight=1)
        shot = wave.enemies.playerShot
        shot.hit = False
        shot.damage = 0
        visual._T.impacts = lua.table()
        visual._T.enemyCenterCache = lua.table_from({"ruid-target": lua.eval("Vector2(0.2,-0.1)")})
        visual._T.enemyCenterReady = lua.table_from({"ruid-target": True})
        for _ in range(100):
            if visual._T.lastImpactSequence == 1:
                break
            visual.UpdateBattleVisuals(visual, 0.05)
        self.assertEqual(visual._T.lastImpactSequence, 1)
        self.assertEqual(len(visual._T.impacts), 0)
        self.assertEqual(len(lua.globals()._DamageSkinService.calls), 0)
        self.assertEqual(len(lua.globals()._DamageSkinService.textCalls), 1)
        self.assertIsNone(visual._T.hitPoses[2])
        call = lua.globals()._DamageSkinService.textCalls[1]
        self.assertEqual(len(call), 9)
        self.assertEqual(call[2], "3271c3e79bf04ecba9a107d55495970d")
        self.assertEqual(call[3], "MissEnum")
        self.assertIsInstance(call[3], str)
        anchor = visual._T.damageNumbers[1].entity
        monster = visual._T.waveViews[2]
        expected = visual.GetBattleEnemyCenter(visual, monster.TransformComponent.WorldPosition, "ruid-target")
        expected = lua.eval(f"Vector3({expected.x},{monster.TransformComponent.WorldPosition.y+0.15},{monster.TransformComponent.WorldPosition.z})")
        assert_vec(self, anchor.TransformComponent.Position, expected)
        self.assertEqual(lua.globals()._DamageSkinService.textCalls[1][5].x, 0)
        self.assertEqual(lua.globals()._DamageSkinService.textCalls[1][5].y, 0)
        self.assertTrue(anchor.valid)
        visual.CompletePlayerShotVisual(visual, visual._T.playerShotEndPosition)
        self.assertEqual(len(lua.globals()._DamageSkinService.textCalls), 1)

    def test_legacy_shot_without_damage_keeps_hit_but_spawns_no_number(self):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual, elapsed=0.9, flight=1)
        self.assertIsNone(wave.enemies.playerShot.damage)
        self.assertIsNone(wave.enemies.playerShot.hit)
        visual._T.enemyCenterCache = lua.table_from({"ruid-target": lua.eval("Vector2(0,0)")})
        visual._T.enemyCenterReady = lua.table_from({"ruid-target": True})
        for _ in range(100):
            if visual._T.lastImpactSequence == 1:
                break
            visual.UpdateBattleVisuals(visual, 0.05)
        self.assertEqual(visual._T.lastImpactSequence, 1)
        self.assertEqual(len(visual._T.impacts), 1)
        self.assertEqual(len(visual._T.damageNumbers or ()), 0)
        self.assertEqual(len(lua.globals()._DamageSkinService.calls), 0)
        self.assertEqual(len(lua.globals()._DamageSkinService.textCalls), 0)

    def test_damage_anchor_cap_ttl_off_map_and_release_cleanup(self):
        lua, visual = visual_runtime()
        visual._T.playerShotHit = True
        visual._T.playerShotDamage = 1
        visual._T.playerShotCritical = False
        for index in range(17):
            visual.ShowBattleDamageNumber(visual, lua.eval(f"Vector3({index},2,0)"))
        self.assertEqual(len(visual._T.damageNumbers), 16)
        first = lua.globals()._SpawnService.spawned[1]
        self.assertEqual(first.destroyCount, 1)
        last = visual._T.damageNumbers[16].entity
        self.assertTrue(last.valid)
        self.assertEqual(len(lua.globals()._DamageSkinService.calls), 17)

        lua.globals()._UtilLogic.ElapsedSeconds = 1.2
        visual.UpdateBattleDamageNumbers(visual)
        self.assertEqual(len(visual._T.damageNumbers), 0)
        self.assertFalse(last.valid)

        lua.globals()._UtilLogic.ElapsedSeconds = 2
        visual.ShowBattleDamageNumber(visual, lua.eval("Vector3(4,5,0)"))
        offmap = visual._T.damageNumbers[1].entity
        lua.execute('otherMap={Name="other"}; _UserService.LocalPlayer.CurrentMap=otherMap')
        visual.UpdateBattleDamageNumbers(visual)
        self.assertEqual(len(visual._T.damageNumbers), 0)
        self.assertFalse(offmap.valid)

        lua.execute('_UserService.LocalPlayer.CurrentMap=map')
        lua.globals()._UtilLogic.ElapsedSeconds = 3
        visual.ShowBattleDamageNumber(visual, lua.eval("Vector3(6,7,0)"))
        to_release = visual._T.damageNumbers[1].entity
        visual.ReleaseLocalViews(visual)
        self.assertEqual(len(visual._T.damageNumbers), 0)
        self.assertFalse(to_release.valid)

    def test_local_avatar_sorting_is_saved_only_aboard_and_restored_on_leave(self):
        lua, visual = visual_runtime()
        lua.execute("""
            local avatar={SortingLayer="MapLayer4",OrderInLayer=7,IgnoreMapLayerCheck=false}
            local remoteAvatar={SortingLayer="MapLayer2",OrderInLayer=2,IgnoreMapLayerCheck=false}
            _UserService.LocalPlayer.CurrentMap=map
            _UserService.LocalPlayer.CurrentMapName="map_airship_deck"
            _UserService.LocalPlayer.AvatarRendererComponent=avatar
            remote={valid=true,AvatarRendererComponent=remoteAvatar}
            visualProxy=TestVisual
        """)
        visual.localViewsActive = True
        visual.GetMapSortingLayer = lua.eval("function(self) return \"MapLayer6\" end")
        avatar = lua.globals()._UserService.LocalPlayer.AvatarRendererComponent
        remote_avatar = lua.globals().remote.AvatarRendererComponent

        visual.SyncLocalAvatarSorting(visual)
        self.assertEqual(avatar.SortingLayer, "MapLayer6")
        self.assertEqual(avatar.OrderInLayer, 4)
        self.assertTrue(avatar.IgnoreMapLayerCheck)
        self.assertEqual(remote_avatar.SortingLayer, "MapLayer2")
        self.assertEqual(remote_avatar.OrderInLayer, 2)

        lua.execute("_UserService.LocalPlayer.CurrentMap=map_port; _UserService.LocalPlayer.CurrentMapName=\"map_ludus_port\"")
        visual.SyncLocalAvatarSorting(visual)
        self.assertEqual(avatar.SortingLayer, "MapLayer4")
        self.assertEqual(avatar.OrderInLayer, 7)
        self.assertFalse(avatar.IgnoreMapLayerCheck)

    def test_local_avatar_sorts_after_actual_cannon_base_and_barrel(self):
        lua, visual = visual_runtime()
        bind_cannon_controller(lua)
        lua.execute("""
            local base=entity(Vector3(0,0,0))
            local rear=entity(Vector3(0,0,0))
            local barrel=entity(Vector3(0,0,0))
            local turret=entity(Vector3(0,0,0))
            local hull=entity(Vector3(0,0,0))
            local controller=setmetatable({ready=false,mountFacing=1,baseView=base,
                rearBaseView=rear,rearArtworkScale=0.6,
                _T={baseArtworkOffset=Vector3(0,0,0),rearArtworkOffset=Vector3(0,0,0)},
                AimAt=function() end},
                {__index=CannonController})
            TestVisual.testTurretController=controller
            function turret:GetChildByName(name)
                if name=="Base" then return base end
                if name=="RearBase" then return rear end
                if name=="Barrel" then return barrel end
            end
            function turret:GetComponent(name) return controller end
            hull.TransformComponent.ToWorldPoint=function(self,p) return Vector3(p.x,p.y,p.z) end
            hull.TransformComponent.WorldRotation=Vector3(0,0,0)
            local avatar={SortingLayer="MapLayer4",OrderInLayer=7,IgnoreMapLayerCheck=false}
            _UserService.LocalPlayer.CurrentMap=map
            _UserService.LocalPlayer.AvatarRendererComponent=avatar
            TestVisual.localCannonTurret=turret
            TestVisual.localHullView=hull
            TestVisual.appliedShipId="small_sampan"
            TestVisual._T.cannonDefinition={socket={x=50,y=20},turretScale=0.3}
            TestVisual._T.shipHullSprite={PixelPerUnit=100,IsLoadComplete=true,PivotPixel={x=50,y=20}}
            TestVisual.GetMapFlipX=function(self) return false end
            TestVisual.GetCannonAimTarget=function(self) return Vector3(10,0,0) end
            TestVisual.hullSortTarget=hull.SpriteRendererComponent
            TestVisual.hullSortTarget.OrderInLayer=0
            TestVisual.shipFrontSortTarget=entity(Vector3(0,0,0)).SpriteRendererComponent
            TestVisual.shipFrontSortTarget.OrderInLayer=10
            TestVisual.baseSortTarget=base.SpriteRendererComponent
            TestVisual.rearSortTarget=rear.SpriteRendererComponent
            TestVisual.barrelSortTarget=barrel.SpriteRendererComponent
        """)
        visual.localViewsActive = True
        visual.GetMapSortingLayer = lua.eval("function(self) return \"MapLayer6\" end")
        visual.SyncCannonTurret(visual, 0.016)
        rear_order = lua.globals().TestVisual.rearSortTarget.OrderInLayer
        base_order = lua.globals().TestVisual.baseSortTarget.OrderInLayer
        barrel_order = lua.globals().TestVisual.barrelSortTarget.OrderInLayer
        self.assertEqual(rear_order, 1)
        self.assertEqual(barrel_order, 2)
        self.assertEqual(base_order, 3)
        self.assertFalse(lua.globals().TestVisual.rearSortTarget.Enable)
        self.assertFalse(lua.globals().TestVisual.baseSortTarget.Enable)
        self.assertFalse(lua.globals().TestVisual.barrelSortTarget.Enable)

        lua.globals().TestVisual.testTurretController.ready = True
        visual.SyncCannonTurret(visual, 0.016)
        visual.SyncLocalAvatarSorting(visual)
        hull_order = lua.globals().TestVisual.hullSortTarget.OrderInLayer
        avatar_order = lua.globals()._UserService.LocalPlayer.AvatarRendererComponent.OrderInLayer
        ship_front_order = lua.globals().TestVisual.shipFrontSortTarget.OrderInLayer
        self.assertEqual(hull_order, 0)
        self.assertEqual(rear_order, 1)
        self.assertEqual(barrel_order, 2)
        self.assertEqual(base_order, 3)
        self.assertEqual(avatar_order, 4)
        self.assertEqual(ship_front_order, 10)
        self.assertTrue(lua.globals().TestVisual.rearSortTarget.Enable)
        self.assertTrue(lua.globals().TestVisual.baseSortTarget.Enable)
        self.assertTrue(lua.globals().TestVisual.barrelSortTarget.Enable)
        self.assertGreater(avatar_order, base_order)
        self.assertGreater(ship_front_order, avatar_order)

    def test_cannon_base_mirroring_keeps_socket_pivot_fixed_and_follows_boat_flip(self):
        lua, visual = visual_runtime()
        bind_cannon_controller(lua)
        lua.execute("""
            local base=entity(Vector3(0,0,0))
            local rear=entity(Vector3(0,0,0))
            local barrel=entity(Vector3(0,0,0))
            local turret=entity(Vector3(0,0,0))
            local hull=entity(Vector3(0,0,0))
            local controller=setmetatable({ready=true,mountFacing=1,mountHeightScale=1.15,mountLift=0.5595,baseView=base,
                rearBaseView=rear,rearArtworkScale=0.73,mountFootPixelY=200,mountSocketPixelY=573,mountPixelPerUnit=100,
                _T={baseArtworkOffset=Vector3(1.25,0.5,0),rearArtworkOffset=Vector3(-0.8,0.37,0)},
                AimAt=function(self,target) self.lastAimTarget=target end},
                {__index=CannonController})
            TestVisual.testTurretController=controller
            function turret:GetChildByName(name)
                if name=="Base" then return base end
                if name=="RearBase" then return rear end
                if name=="Barrel" then return barrel end
            end
            function turret:GetComponent(name) return controller end
            hull.TransformComponent.ToWorldPoint=function(self,p) return Vector3(p.x,p.y,p.z) end
            hull.TransformComponent.WorldRotation=Vector3(0,0,0)
            TestVisual.localCannonTurret=turret
            TestVisual.localHullView=hull
            TestVisual.appliedShipId="small_sampan"
            TestVisual._T.cannonDefinition={socket={x=50,y=20},turretScale=0.3}
            TestVisual._T.shipHullSprite={PixelPerUnit=100,IsLoadComplete=true,PivotPixel={x=50,y=20}}
            TestVisual.boatFlipX=false
            TestVisual.GetMapFlipX=function(self) return self.boatFlipX end
            TestVisual.GetCannonAimTarget=function(self) return Vector3(10,4,0) end
            TestVisual.baseSortTarget=base.SpriteRendererComponent
            TestVisual.barrelSortTarget=barrel.SpriteRendererComponent
        """)
        visual.GetMapSortingLayer = lua.eval('function(self) return "MapLayer6" end')
        controller = lua.globals().TestVisual.testTurretController
        # 透過視覺同步選方向；敵方瞄準目標固定不變，砲座方向應只跟船身 FlipX。
        visual.SyncCannonTurret(visual, 0.016)
        self.assertEqual(controller.mountFacing, -1)
        base_view = lua.globals().TestVisual.localCannonTurret.GetChildByName(
            lua.globals().TestVisual.localCannonTurret, "Base"
        )
        rear_view = lua.globals().TestVisual.localCannonTurret.GetChildByName(
            lua.globals().TestVisual.localCannonTurret, "RearBase"
        )
        base_transform = base_view.TransformComponent
        rear_transform = rear_view.TransformComponent
        offset = controller._T.baseArtworkOffset
        rear_offset = controller._T.rearArtworkOffset
        rear_scale = controller.rearArtworkScale
        first_position = lua.eval(
            "function(p) return Vector3(p.x,p.y,p.z) end"
        )(base_transform.Position)
        first_socket_x = base_transform.Position.x - offset.x * base_transform.Scale.x
        first_socket_y = base_transform.Position.y - offset.y * controller.mountHeightScale
        first_rear_socket_x = rear_transform.Position.x - rear_offset.x / rear_scale * rear_transform.Scale.x
        first_rear_socket_y = rear_transform.Position.y - rear_offset.y / rear_scale * rear_transform.Scale.y
        first_target = controller.lastAimTarget
        self.assertAlmostEqual(first_socket_x, 0, places=7)
        self.assertAlmostEqual(first_socket_y, controller.mountLift, places=7)
        pivot_pixel_y = controller.mountSocketPixelY + offset.y*controller.mountPixelPerUnit
        foot_world_y = base_transform.Position.y + (controller.mountFootPixelY-pivot_pixel_y)/controller.mountPixelPerUnit*controller.mountHeightScale
        self.assertAlmostEqual(foot_world_y, (controller.mountFootPixelY-controller.mountSocketPixelY)/controller.mountPixelPerUnit, places=7)
        self.assertAlmostEqual(first_rear_socket_x, 0, places=7)
        self.assertAlmostEqual(first_rear_socket_y, controller.mountLift, places=7)
        self.assertEqual(base_transform.Scale.x, -1)
        first_rear_position = lua.eval("function(p) return Vector3(p.x,p.y,p.z) end")(rear_transform.Position)

        # 同方向重套 production 方法時，位置必須由原始 offset 重算，不累積位移。
        for _ in range(3):
            controller.SetMountFacing(controller, -1)
        self.assertAlmostEqual(base_transform.Position.x, first_position.x, places=7)
        self.assertAlmostEqual(base_transform.Position.y, first_position.y, places=7)
        self.assertAlmostEqual(base_transform.Position.x - offset.x * base_transform.Scale.x, 0, places=7)
        self.assertAlmostEqual(rear_transform.Position.x, first_rear_position.x, places=7)
        self.assertAlmostEqual(rear_transform.Position.y, first_rear_position.y, places=7)
        self.assertAlmostEqual(rear_transform.Position.x - rear_offset.x * controller.mountFacing, 0, places=7)
        self.assertAlmostEqual(rear_transform.Position.y - rear_offset.y * controller.mountHeightScale, controller.mountLift, places=7)

        lua.globals().TestVisual.boatFlipX = True
        visual.SyncCannonTurret(visual, 0.016)
        self.assertEqual(controller.mountFacing, 1)
        self.assertEqual(base_transform.Scale.x, 1)
        self.assertAlmostEqual(base_transform.Position.x, offset.x, places=7)
        self.assertAlmostEqual(base_transform.Position.x - offset.x * base_transform.Scale.x, 0, places=7)
        self.assertAlmostEqual(base_transform.Position.y - offset.y * controller.mountHeightScale, controller.mountLift, places=7)
        self.assertAlmostEqual(rear_transform.Position.x - rear_offset.x * controller.mountFacing, 0, places=7)
        self.assertAlmostEqual(rear_transform.Position.y - rear_offset.y * controller.mountHeightScale, controller.mountLift, places=7)
        self.assertAlmostEqual(controller.lastAimTarget.x, first_target.x, places=7)
        self.assertAlmostEqual(controller.lastAimTarget.y, first_target.y, places=7)


    def test_release_ship_details_destroys_owned_views_once(self):
        lua, visual = visual_runtime()
        first = lua.globals().entity(lua.eval("Vector3(1,2,0)"))
        second = lua.globals().entity(lua.eval("Vector3(3,4,0)"))
        visual._T.detailViews = lua.table_from([first, second])

        visual.ReleaseShipDetails(visual)

        self.assertFalse(first.valid)
        self.assertFalse(second.valid)
        self.assertEqual(first.destroyCount, 1)
        self.assertEqual(second.destroyCount, 1)
        self.assertEqual(len(visual._T.detailViews), 0)

        visual.ReleaseShipDetails(visual)
        self.assertEqual(first.destroyCount, 1)
        self.assertEqual(second.destroyCount, 1)

    def test_release_local_views_destroys_turret_and_invalidates_pending_hull_callback(self):
        lua, visual = visual_runtime()
        turret = lua.globals().entity(lua.eval("Vector3(1,2,0)"))
        visual.localCannonTurret = turret
        visual._T.shipVisualGeneration = 7
        visual._T.shipHullSprite = lua.table()
        visual._T.cannonDefinition = lua.table()
        visual._T.cannonSocketReady = True

        visual.ReleaseLocalViews(visual)

        self.assertEqual(visual._T.shipVisualGeneration, 8)
        self.assertIsNone(visual.localCannonTurret)
        self.assertIsNone(visual._T.shipHullSprite)
        self.assertIsNone(visual._T.cannonDefinition)
        self.assertFalse(visual._T.cannonSocketReady)
        self.assertFalse(turret.valid)
        self.assertEqual(turret.destroyCount, 1)

        visual.ReleaseLocalViews(visual)
        self.assertEqual(turret.destroyCount, 1)
        self.assertEqual(visual._T.shipVisualGeneration, 9)


class HitPoseVisualTests(unittest.TestCase):
    def launch_hit_to_completion(self, *, elapsed=0.9):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual, elapsed=0, flight=1)
        wave.enemies.playerShot.damage = 12
        wave.enemies.playerShot.critical = False
        wave.enemies.playerShot.hit = True
        visual._T.enemyCenterCache = lua.table_from({"ruid-target": lua.eval("Vector2(0,0)")})
        visual._T.enemyCenterReady = lua.table_from({"ruid-target": True})
        for _ in range(100):
            if visual._T.lastImpactSequence == 1:
                break
            visual.UpdateBattleVisuals(visual, 0.05)
        self.assertEqual(visual._T.lastImpactSequence, 1)
        return lua, visual, battle, wave

    def test_hit_pose_uses_original_uid_clip_roams_and_restores_without_rewriting_same_clip(self):
        lua, visual, battle, wave = self.launch_hit_to_completion()
        view = visual._T.waveViews[2]
        self.assertEqual(view.SpriteRendererComponent.SpriteRUID, "hit1-target")
        self.assertEqual(visual._T.hitPoses[2].originalRuid, "ruid-target")
        writes_during_hit = view.SpriteRendererComponent.SpriteRUIDWrites
        position_during_hit = view.TransformComponent.Position
        visual.UpdateBattleVisuals(visual, 0.08)
        moved_during_hit = view.TransformComponent.Position
        self.assertNotAlmostEqual(moved_during_hit.x, position_during_hit.x, places=6)
        self.assertEqual(view.SpriteRendererComponent.SpriteRUID, "hit1-target")
        self.assertEqual(view.SpriteRendererComponent.SpriteRUIDWrites, writes_during_hit)
        visual.UpdateBattleVisuals(visual, 0.08)
        self.assertEqual(view.SpriteRendererComponent.SpriteRUIDWrites, writes_during_hit)
        visual.UpdateBattleVisuals(visual, 0.16)
        self.assertEqual(view.SpriteRendererComponent.SpriteRUID, "ruid-target")
        writes_after_restore = view.SpriteRendererComponent.SpriteRUIDWrites
        self.assertEqual(writes_after_restore, writes_during_hit+1)
        visual.UpdateBattleVisuals(visual, 0.05)
        self.assertEqual(view.SpriteRendererComponent.SpriteRUIDWrites, writes_after_restore)

    def test_hit_completion_uses_shot_animation_route_at_immutable_impact_time(self):
        lua, visual = visual_runtime()
        view = lua.globals().entity(lua.eval("Vector3(0,0,0)"))
        visual._T.waveViews = lua.table_from({2: view})
        visual._T.completingShotVisual = lua.table_from({
            "sequence": 9, "targetUid": 2, "targetRuid": "ruid-target",
            "targetPackId": "target", "hit": True, "damage": 12,
            "critical": False, "impactTime": 12.75,
            "view": lua.globals().entity(lua.eval("Vector3(0,0,0)")),
        })
        visual._Test = lua.table()
        visual.GetBattleRoamPosition = lua.eval("""function(self,uid,elapsed,animationRuid)
            self._Test.hitRouteCall={uid=uid,elapsed=elapsed,animationRuid=animationRuid}
            if animationRuid=="ruid-target" then return Vector3(7,8,0) end
            return Vector3(-7,-8,0)
        end""")
        visual.GetBattleTargetCenter = lua.eval("function(self,uid,ruid,elapsed) return Vector3(7,8,0) end")
        visual.ShowBattleDamageNumber = lua.eval("function(self,position,shot) end")

        visual.CompletePlayerShotVisual(visual, lua.eval("Vector3(7,8,0)"))

        call = visual._Test.hitRouteCall
        self.assertEqual(call.uid, 2)
        self.assertAlmostEqual(call.elapsed, 12.75)
        self.assertEqual(call.animationRuid, "ruid-target")
        assert_vec(self, view.TransformComponent.Position, lua.eval("Vector3(7,8,0)"))
        self.assertEqual(view.SpriteRendererComponent.SpriteRUID, "hit1-target")

    def test_miss_never_starts_hit_pose(self):
        lua, visual = visual_runtime()
        battle, wave = shot_fixture(lua, visual, elapsed=0.9, flight=1)
        wave.enemies.playerShot.hit = False
        wave.enemies.playerShot.targetId = "target"
        visual._T.enemyCenterCache = lua.table_from({"ruid-target": lua.eval("Vector2(0,0)")})
        visual._T.enemyCenterReady = lua.table_from({"ruid-target": True})
        visual.UpdateBattleVisuals(visual, 0.05)
        visual.UpdateBattleVisuals(visual, 0.1)
        self.assertIsNone(visual._T.hitPoses[2])
        self.assertEqual(visual._T.waveViews[2].SpriteRendererComponent.SpriteRUID, "ruid-target")

    def test_dead_hit_uid_keeps_pose_then_only_that_entity_is_destroyed_and_release_clears(self):
        lua, visual, battle, wave = self.launch_hit_to_completion()
        dead_view = visual._T.waveViews[2]
        other_view = visual._T.waveViews[3]
        other_position = other_view.TransformComponent.Position
        self.assertEqual(dead_view.SpriteRendererComponent.SpriteRUID, "hit1-target")
        wave.enemies = lua.table_from([
            lua.table(uid=1,id="primary",animationRuid="ruid-primary",hp=10),
            lua.table(uid=3,id="other",animationRuid="ruid-other",hp=10),
        ])
        visual.UpdateBattleHitPoses(visual, 0.1, wave)
        self.assertTrue(visual._T.hitPoses[2].isDead)
        frozen_position = dead_view.TransformComponent.Position
        visual.UpdateBattleWaveViews(visual, battle, lua.globals().map)
        assert_vec(self, dead_view.TransformComponent.Position, frozen_position)
        assert_vec(self, other_view.TransformComponent.Position, other_position)
        visual.UpdateBattleHitPoses(visual, 0.19, wave)
        self.assertTrue(dead_view.valid)
        visual.UpdateBattleHitPoses(visual, 0.02, wave)
        self.assertFalse(dead_view.valid)
        self.assertEqual(dead_view.destroyCount, 1)
        self.assertIsNone(visual._T.waveViews[2])
        self.assertTrue(other_view.valid)
        assert_vec(self, other_view.TransformComponent.Position, other_position)

        visual.StartBattleHitPose(visual, 3, "other", "ruid-other")
        self.assertEqual(visual._T.hitPoses[3].hitRuid, "hit1-other")
        visual.ReleaseBattleVisuals(visual)
        self.assertEqual(len(visual._T.hitPoses), 0)
        self.assertFalse(other_view.valid)

    def test_hit_clip_preload_is_current_wave_only_deduplicated_and_cached(self):
        lua, visual = visual_runtime()
        wave = lua.eval("""{
            id="mixed",
            enemies={
                {uid=1,id="target",animationRuid="ruid-target"},
                {uid=2,id="target",animationRuid="ruid-target"},
                {uid=3,id="primary",animationRuid="ruid-primary"}
            }}""")
        visual.PreloadBattleMonsterHitAnimations(visual, wave)
        service = lua.globals()._ResourceService
        self.assertEqual(len(service.calls), 1)
        requested = [service.calls[1].ids[i] for i in range(1,len(service.calls[1].ids)+1)]
        self.assertEqual(requested, ["hit1-target", "hit1-primary"])
        service.calls[1].callback(lua.table_from(["Success", "Success"]))
        visual.PreloadBattleMonsterHitAnimations(visual, wave)
        self.assertEqual(len(service.calls), 1)
        expanded = lua.eval("""{
            id="mixed",
            enemies={
                {uid=1,id="target"},
                {uid=2,id="other"}
            }}""")
        visual.PreloadBattleMonsterHitAnimations(visual, expanded)
        self.assertEqual(len(service.calls), 2)
        added = [service.calls[2].ids[i] for i in range(1,len(service.calls[2].ids)+1)]
        self.assertEqual(added, ["hit1-other"])



class MissTextAnchorTests(unittest.TestCase):
    def test_small_and_large_monsters_use_frame_top_offset_from_actual_world_position(self):
        for top_offset in (0.45, 2.8):
            with self.subTest(top_offset=top_offset):
                lua, visual = visual_runtime()
                visual._T.waveViews = lua.table()
                view = lua.eval("entity(Vector3(-9,-8,0))")
                view.TransformComponent.ActualWorldPosition = lua.eval("Vector3(12,7,3)")
                visual._T.waveViews[4] = view
                visual._T.enemyCenterCache = lua.table_from({"ruid-sized": lua.eval("Vector2(0.4,-0.2)")})
                visual._T.enemyTopOffsetCache = lua.table_from({"ruid-sized": top_offset})
                result = visual.GetBattleMissTextPosition(visual, 4, "ruid-sized", 3.25)
                self.assertAlmostEqual(result.x, 12 - 0.4*1.5, places=7)
                self.assertAlmostEqual(result.y, 7 + top_offset + 0.15, places=7)
                self.assertAlmostEqual(result.z, 3, places=7)
                # world anchor is deliberatey distinct from the local view position.
                self.assertNotAlmostEqual(result.x, -9, places=3)
                self.assertNotAlmostEqual(result.y, -8, places=3)

    def test_missing_view_falls_back_to_the_same_uids_roam_position(self):
        lua, visual = visual_runtime()
        visual._T.waveViews = lua.table()
        visual._T.enemyCenterCache = lua.table_from({"ruid-fallback": lua.eval("Vector2(0.2,0.3)")})
        visual._T.enemyTopOffsetCache = lua.table_from({"ruid-fallback": 1.1})
        uid, elapsed = 7, 2.75
        roam = visual.GetBattleRoamPosition(visual, uid, elapsed)
        result = visual.GetBattleMissTextPosition(visual, uid, "ruid-fallback", elapsed)
        self.assertAlmostEqual(result.x, roam.x-0.2*1.5, places=7)
        self.assertAlmostEqual(result.y, roam.y+1.1+0.15, places=7)
        other = visual.GetBattleRoamPosition(visual, uid+1, elapsed)
        self.assertNotAlmostEqual(result.y, other.y+1.1+0.15, places=5)



class AtomicAirProjectionTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute("""
            log=function(...) end
            isvalid=function(value) return value ~= nil and value.valid ~= false end
            _UtilLogic={ElapsedSeconds=50,ServerElapsedSeconds=50}
            _UserService={LocalPlayer={valid=true,PlayerComponent={UserId="captain"}}}
            State={_T={}}
            _GreatVoyageAdventureController={_T={},calls=0,
                ReceiveAirBattleSnapshot=function(self,id,phase,airspaceId,enemyId,enemyName,enemyHp,enemyMaxHp,
                    playerHp,playerMaxHp,remainingSeconds,outcome,playerShotSequence,enemyShotSequence,
                    playerShotElapsed,enemyShotElapsed,playerId)
                    self.calls=self.calls+1
                    self.clientAirBattle={id=id,phase=phase,airspaceId=airspaceId,enemyId=enemyId,
                        enemyName=enemyName,enemyHp=enemyHp,enemyMaxHp=enemyMaxHp,playerHp=playerHp,
                        playerMaxHp=playerMaxHp,remainingSeconds=remainingSeconds,outcome=outcome,
                        playerShotSequence=playerShotSequence,enemyShotSequence=enemyShotSequence,
                        playerShotElapsed=playerShotElapsed,enemyShotElapsed=enemyShotElapsed}
                end,
                RefreshAirBattleDisplay=function(self) self.refreshes=(self.refreshes or 0)+1 end}
        """)
        bind(self.lua, "State", STATE, [
            "PublishAirBattleSnapshot", "ReceiveAirWaveSnapshot", "ReceiveAirBattleSnapshot"
        ])
        self.state = self.lua.globals().State
        self.controller = self.lua.globals()._GreatVoyageAdventureController

    def test_publish_projects_one_atomic_wave_with_monotonic_serial_and_metadata(self):
        bind(self.lua, "State", STATE, ["PublishAirBattleSnapshot"])
        battle = self.lua.execute("""
            local b={id="b-7",phase="active",airspaceId="sky",enemyId="first",enemyName="第一隻",
                enemyHp=9,enemyMaxHp=12,endsAt=70,playerShotSequence=4,enemyShotSequence=2,
                lastPlayerShotAt=49,lastEnemyShotAt=48,flightSeconds=0.6,kills=1,
                lastPlayerShotTarget={uid=2,id="second",animationRuid="ruid-second"},
                lastEnemyShotSource={uid=3,animationRuid="ruid-third"},
                enemies={
                    {uid=1,id="first",name="第一隻",hp=0,maxHp=12,active=true},
                    {uid=2,id="second",name="第二隻",hp=7,maxHp=10,active=true,animationRuid="ruid-second",bounty=30},
                    {uid=3,id="third",name="第三隻",hp=8,maxHp=8,active=false,animationRuid="ruid-third",bounty=40}}
            }
            return b
        """)
        state = self.lua.table(airBattle=battle, ship=self.lua.table(hull=500,maxHull=700), pendingBounty=20,bountyCredit=3)
        self.state.PublishAirBattleSnapshot(self.state, "captain", state)
        first_wave = self.controller._T.airWave
        self.assertEqual(first_wave.id, "b-7")
        self.assertEqual(first_wave.remaining, 2)
        self.assertEqual(first_wave.total, 3)
        self.assertEqual(first_wave.kills, 1)
        self.assertEqual(len(first_wave.enemies), 1)
        self.assertEqual(first_wave.enemies[1].uid, 2)
        self.assertEqual(first_wave.enemies.playerShot.targetUid, 2)
        self.assertEqual(first_wave.enemies.playerShot.sequence, 4)
        self.assertEqual(first_wave.enemies.enemyShot.sourceUid, 3)
        self.assertEqual(first_wave.enemies.projection.phase, "active")
        serial1 = first_wave.enemies.projection.serial
        self.state.PublishAirBattleSnapshot(self.state, "captain", state)
        second_wave = self.controller._T.airWave
        self.assertEqual(second_wave.enemies.projection.serial, serial1 + 1)
        self.assertEqual(self.controller.calls, 2)

    def test_out_of_order_and_legacy_scalar_cannot_override_atomic_won(self):
        def receive(serial, phase, enemy_id):
            projection = self.lua.table(
                serial=serial,id="atomic",phase=phase,airspaceId="sky",enemyId=enemy_id,
                enemyName=enemy_id,enemyHp=0 if phase == "won" else 9,enemyMaxHp=9,
                playerHp=500,playerMaxHp=700,remainingSeconds=0 if phase == "won" else 20,
                outcome=phase,playerShotSequence=3,enemyShotSequence=1,
                playerShotElapsed=0.4,enemyShotElapsed=0.2,
            )
            enemies = self.lua.table(projection=projection)
            self.state.ReceiveAirWaveSnapshot(self.state,"atomic",enemies,0 if phase=="won" else 1,2,2 if phase=="won" else 1,20,0,"captain")

        receive(2, "won", "last")
        calls_after_won = self.controller.calls
        retained_wave = self.controller._T.airWave
        receive(1, "active", "stale")
        self.assertEqual(self.controller.calls, calls_after_won)
        self.assertEqual(self.controller._T.airWave.enemies.projection.serial, retained_wave.enemies.projection.serial)
        self.assertEqual(self.controller.clientAirBattle.phase, "won")
        self.assertEqual(self.controller.clientAirBattle.enemyId, "last")
        self.assertEqual(self.controller._T.airProjectionSerial, 2)
        self.state.ReceiveAirBattleSnapshot(
            self.state,"atomic","active","sky","legacy","舊快照",9,9,500,700,30,"",
            2,1,0.1,0.1,"captain"
        )
        self.assertEqual(self.controller.calls, calls_after_won)
        self.assertEqual(self.controller.clientAirBattle.phase, "won")


class EnemyCenterPreloadRetryTests(unittest.TestCase):
    def setUp(self):
        self.lua, self.visual = visual_runtime()
        bind(self.lua, "TestVisual", VISUAL, ["LoadBattleEnemyCenter"])
        self.lua.execute("""
            _ResourceService.pending={}
            _ResourceService.calls=0
            _ResourceService.clip=nil
            _ResourceService.PreloadAsync=function(self,ids,callback)
                self.calls=self.calls+1
                table.insert(self.pending,{ruid=ids[1],callback=callback})
            end
            _ResourceService.LoadAnimationClipAndWait=function(self,ruid) return self.clip end
            _UtilLogic.ElapsedSeconds=100
            _UtilLogic.ServerElapsedSeconds=100
        """)

    def set_time(self, seconds):
        self.lua.globals()._UtilLogic.ElapsedSeconds = seconds
        self.lua.globals()._UtilLogic.ServerElapsedSeconds = seconds

    def set_unready_clip(self):
        self.lua.execute("""
            _ResourceService.clip={IsLoadComplete=false,Frames={ToTable=function(self) return {} end}}
        """)

    def set_ready_clip(self):
        self.lua.execute("""
            _ResourceService.clip={IsLoadComplete=true,Frames={ToTable=function(self)
                return {
                    {FrameSprite={IsLoadComplete=true,PixelPerUnit=100,Width=100,Height=80,PivotPixel={x=40,y=20}}},
                    {FrameSprite={IsLoadComplete=true,PixelPerUnit=100,Width=100,Height=100,PivotPixel={x=30,y=20}}}
                }
            end}}
        """)

    def complete_pending(self, index):
        pending = self.lua.globals()._ResourceService.pending[index]
        pending.callback(self.lua.table())

    def test_failed_load_cools_down_then_native_frames_set_positive_center(self):
        self.set_unready_clip()
        self.visual.LoadBattleEnemyCenter(self.visual, "ruid-x")
        self.complete_pending(1)
        self.visual.LoadBattleEnemyCenter(self.visual, "ruid-x")
        self.assertEqual(self.lua.globals()._ResourceService.calls, 1)
        self.assertFalse(self.visual._T.enemyCenterReady["ruid-x"] or False)
        self.set_time(101)
        self.visual.LoadBattleEnemyCenter(self.visual, "ruid-x")
        self.assertEqual(self.lua.globals()._ResourceService.calls, 2)
        self.set_ready_clip()
        self.complete_pending(2)
        self.assertTrue(self.visual._T.enemyCenterReady["ruid-x"])
        self.assertAlmostEqual(self.visual._T.enemyCenterCache["ruid-x"].x, 0.15, places=7)
        self.assertAlmostEqual(self.visual._T.enemyCenterCache["ruid-x"].y, 0.25, places=7)
        self.assertGreater(self.visual._T.enemyMissRadius["ruid-x"], 0)
        self.assertAlmostEqual(self.visual._T.enemyTopOffsetCache["ruid-x"], 1.2, places=7)

    def test_three_failed_loads_stop_retries(self):
        self.set_unready_clip()
        for attempt, now in enumerate((200, 201, 202), start=1):
            self.set_time(now)
            self.visual.LoadBattleEnemyCenter(self.visual, "ruid-bad")
            self.complete_pending(attempt)
        self.assertEqual(self.lua.globals()._ResourceService.calls, 3)
        self.set_ready_clip()
        self.set_time(210)
        for _ in range(20):
            self.visual.LoadBattleEnemyCenter(self.visual, "ruid-bad")
        self.assertEqual(self.lua.globals()._ResourceService.calls, 3)
        self.assertFalse(self.visual._T.enemyCenterReady["ruid-bad"] or False)



class CannonRangeSortingTests(unittest.TestCase):
    def test_range_named_v2_layers_stay_hidden_until_preload_and_use_ship_orders(self):
        lua, _ = visual_runtime()
        bind_cannon_controller(lua)
        bind_cannon_range(lua)
        bind_hull_animation(lua)
        lua.execute("""
            local base=entity(Vector3(0,0,0))
            local rear=entity(Vector3(0,0,0))
            local barrel=entity(Vector3(0,0,0))
            local turret={ready=true,baseView=base,rearBaseView=rear,barrelView=barrel}
            local cannon=entity(Vector3(0,0,0))
            function cannon:GetComponent(name) return turret end
            local hull=entity(Vector3(0,0,0))
            local rearHull=entity(Vector3(0,0,0))
            hull.TransformComponent.ToWorldPoint=function(self,p) return Vector3(p.x,p.y,p.z) end
            local hullFrames=entity(Vector3(0,0,0))
            function hull:AttachChild(child) child.Parent=self end
            local hullAnimation=setmetatable({Entity=hull,ready=false,visible=true,_T={}}, {__index=HullAnimation})
            function hull:AddComponent(name) if name=="GVShipHullAnimation" then self.hullAnimation=hullAnimation end end
            function hull:GetComponent(name) if name=="script.GVShipHullAnimation" then return self.hullAnimation end end
            local front=entity(Vector3(0,0,0))
            local target=entity(Vector3(0,0,0))
            local status=entity(Vector3(0,0,0))
            status.TextGUIRendererComponent={}
            local cameraView=entity(Vector3(0,0,0))
            function cameraView:AddComponent(name) self.CameraComponent={} end
            local rangeEntity=entity(Vector3(0,0,0))
            rangeEntity.Name="map_cannon_test_range"
            local testRange=setmetatable({valid=true,Entity=rangeEntity,_T={detailViews={}},selectedShip=1},
                {__index=CannonRange})
            function testRange:ReleaseShipDetails() self._T.detailViews={} end
            function testRange:ResetRange() end
            function testRange:UpdateStatus() end
            local layerViews={
                stern=entity(Vector3(0,0,0)), bow=entity(Vector3(0,0,0)), mast=entity(Vector3(0,0,0)),
                sail=entity(Vector3(0,0,0)), mechanism=entity(Vector3(0,0,0)), flame=entity(Vector3(0,0,0))}
            _GVCannonShipCatalog={
                GetShipIds=function(self) return {"gear"} end,
                Get=function(self,id) return {id=id,name="Gear",hullRuid="hull-thumb",foregroundRuid="bow-v2",
                    socket={x=896,y=544},turretScale=0.38,animations={},layers={canvasPixels=Vector2(1792,1088),
                    sourceCanvasPixels=Vector2(1608,978),frameSeconds=0.15,items={
                        {role="stern",ruid="stern-v2",offset=Vector2(0,0),order=-2},
                        {role="bow",ruid="bow-v2",offset=Vector2(0,0),order=5},
                        {role="mast",ruid="mast-v2",offset=Vector2(0,0),order=3},
                        {role="sail",frames={"sail-f0","sail-f1","sail-f2","sail-f3"},offset=Vector2(0,0),order=2},
                        {role="mechanism",frames={"mechanism-f0","mechanism-f1","mechanism-f2","mechanism-f3"},offset=Vector2(0,0),order=2},
                        {role="flame",frames={"flame-f0","flame-f1","flame-f2","flame-f3"},offset=Vector2(0,0),order=-3}}}} end}
            _SpawnService.SpawnByModelId=function(self,id,name,pos,parent)
                if name=="RangeCannonS" then return cannon end
                if name=="RangeShipHull" then return hull end
                if name=="RangeShipRear" then return rearHull end
                if name=="RangeShipHullFrames" then return hullFrames end
                if name=="RangeShipFront" then return front end
                if name=="RangeTarget" then return target end
                if name=="RangeStatus" then return status end
                if name=="RangeCamera" then return cameraView end
                if name=="RangeShipLayer_stern" then return layerViews.stern end
                if name=="RangeShipLayer_bow" then return layerViews.bow end
                if name=="RangeShipLayer_mast" then return layerViews.mast end
                if name=="RangeShipLayer_sail" then return layerViews.sail end
                if name=="RangeShipLayer_mechanism" then return layerViews.mechanism end
                if name=="RangeShipLayer_flame" then return layerViews.flame end
            end
            _ResourceService.pendingShip=nil
            _ResourceService.pendingLayers=nil
            _ResourceService.preloadCount=0
            _ResourceService.calls={}
            _ResourceService.PreloadAsync=function(self,ids,callback)
                table.insert(self.calls,ids)
                if ids[1]=="6da58f8e04ed4b2abf7d82310efa89d7" then callback({})
                elseif self.preloadCount==0 then self.preloadCount=1; self.pendingShip=callback
                else self.preloadCount=self.preloadCount+1; self.pendingLayers=callback end
            end
            _ResourceService.LoadSpriteAndWait=function(self,ruid)
                return {IsLoadComplete=true,Width=1608,Height=978,PixelPerUnit=100,PivotPixel=Vector2(804,489)}
            end
            _ResourceService.LoadAnimationClipAndWait=function(self,ruid) return nil end
            _CameraService.GetCurrentCameraComponent=function(self) return {} end
            _CameraService.SwitchCameraTo=function(self,camera) self.activeCamera=camera end
            _InputService={ConnectEvent=function(self,event,callback) return {} end}
            KeyDownEvent={}
            _UserService.LocalPlayer.AvatarRendererComponent={SortingLayer="MapLayer4",OrderInLayer=12,IgnoreMapLayerCheck=false}
            TestRange=testRange
            TestCannon={cannon=cannon,hull=hull,rearHull=rearHull,hullFrames=hullFrames,front=front,base=base,rear=rear,barrel=barrel,
                layerViews=layerViews,hullAnimation=hullAnimation}
        """)

        range = lua.globals().TestRange
        range.StartRange(range)
        views = lua.globals().TestCannon
        avatar = lua.globals()._UserService.LocalPlayer.AvatarRendererComponent
        self.assertEqual(avatar.OrderInLayer, 4)
        self.assertFalse(views.cannon.Visible)
        self.assertFalse(views.hull.SpriteRendererComponent.Enable)
        self.assertFalse(views.front.SpriteRendererComponent.Enable)
        for role in ("stern", "bow", "mast", "sail", "mechanism", "flame"):
            self.assertFalse(views.layerViews[role].SpriteRendererComponent.Enable, role)

        lua.globals()._ResourceService.pendingShip(lua.table())

        # The canonical thumbnail remains the visible fallback while named resources load.
        self.assertTrue(views.hull.SpriteRendererComponent.Enable)
        self.assertFalse(views.front.SpriteRendererComponent.Enable)
        self.assertTrue(views.cannon.Visible)
        self.assertFalse(views.hullAnimation.ready)
        self.assertIsNotNone(lua.globals()._ResourceService.pendingLayers)
        for role in ("stern", "bow", "mast", "sail", "mechanism", "flame"):
            self.assertFalse(views.layerViews[role].SpriteRendererComponent.Enable, role)

        lua.globals()._ResourceService.pendingLayers(lua.table())

        self.assertTrue(views.hullAnimation.ready)
        self.assertFalse(views.hull.SpriteRendererComponent.Enable)
        self.assertFalse(views.front.SpriteRendererComponent.Enable)
        self.assertTrue(views.cannon.Visible)
        expected_orders = {"stern": -2, "bow": 5, "mast": 3, "sail": 2, "mechanism": 2, "flame": -3}
        for role, expected_order in expected_orders.items():
            renderer = views.layerViews[role].SpriteRendererComponent
            self.assertTrue(renderer.Enable, role)
            self.assertEqual(renderer.OrderInLayer, expected_order, role)
            self.assertEqual(renderer.SortingLayer, "MapLayer0", role)
        self.assertEqual(avatar.OrderInLayer, 4)
        self.assertEqual(views.base.SpriteRendererComponent.OrderInLayer, 1)
        self.assertEqual(views.barrel.SpriteRendererComponent.OrderInLayer, 0)
        self.assertEqual(views.rear.SpriteRendererComponent.OrderInLayer, -1)
        self.assertEqual(views.hull.SpriteRendererComponent.OrderInLayer, 2)
        self.assertEqual(views.front.SpriteRendererComponent.OrderInLayer, 10)
        self.assertFalse(views.rear.SpriteRendererComponent.Enable)
        self.assertFalse(views.barrel.SpriteRendererComponent.Enable)
        self.assertFalse(views.base.SpriteRendererComponent.Enable)


class BattleTestViewportGateTests(unittest.TestCase):
    def test_first_test_viewport_waits_for_transition_and_stable_samples(self):
        lua, visual = visual_runtime()
        bind(lua, "TestVisual", VISUAL, ["EnsureBattleTestViewport", "GetBattleRoamPosition", "GetCannonAimTarget", "IsBattleTestMap", "GetBattleSnapshot", "GetBattleWave"])
        lua.globals()._GreatVoyageAdventureController.currentMapName = "map_battle_test"
        lua.globals().TestVisual.Entity.CurrentMap = lua.globals().map_battle_test
        visual._Test = lua.table(muzzle=lua.eval("Vector3(2,3,0)"))
        visual.GetMapFlipX = lua.eval("function(self) return false end")
        visual.localCannonTurret = lua.eval("{TransformComponent={ToWorldPoint=function(self,p) return Vector3(p.x,p.y,p.z) end}}")
        lua.execute("""
            _GreatVoyageAdventureController.clientAirBattle={id="first",phase="active",enemyHp=10}
            _GreatVoyageAdventureController._T.airWave={id="first",receivedAt=0,enemies={}}
            _UILogic.ScreenToWorldPosition=function(self,p) return Vector3(p.x/100,p.y/100,0) end
        """)
        # 尚未鎖定範圍時，炮口瞄準維持閒置方向，不得提早快取舊鏡頭。
        idle = visual.GetCannonAimTarget(visual)
        self.assertAlmostEqual(idle.x, -10)
        self.assertAlmostEqual(idle.y, 0)
        self.assertIsNone(visual._T.roamBounds)
        self.assertIsNone(visual.EnsureBattleTestViewport(visual, 0.016, "first"))
        self.assertIsNone(visual.EnsureBattleTestViewport(visual, 1.9, "first"))
        self.assertIsNone(visual.EnsureBattleTestViewport(visual, 0.1, "first"))
        # 模擬 transition 完成後鏡頭仍移動；必須重設穩定樣本，不能逐幀小漂移累加通過。
        lua.execute("_UILogic.ScreenToWorldPosition=function(self,p) return Vector3(p.x/100+0.2,p.y/100,0) end")
        self.assertIsNone(visual.EnsureBattleTestViewport(visual, 0.1, "first"))
        bounds = visual.EnsureBattleTestViewport(visual, 0.1, "first")
        self.assertIsNotNone(bounds)
        self.assertAlmostEqual(bounds.x, 0.2)
        self.assertAlmostEqual(bounds.width, 19.2)


if __name__ == "__main__":
    unittest.main()
