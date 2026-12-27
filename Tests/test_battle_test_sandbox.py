"""Exercise the sandbox guards and projections against the production mLua methods."""
import re
import unittest
from pathlib import Path

from lupa import LuaRuntime


ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "RootDesk/MyDesk/GreatVoyageVoyageState.mlua"
SERVICE = ROOT / "RootDesk/MyDesk/Combat/GVBattleTestService.mlua"


def bind(lua, target, path, names):
    source = path.read_text(encoding="utf-8")
    for name in names:
        match = re.search(
            r"\tmethod\s+[^\n]+\s+" + name + r"\(([^\n]*)\)\s*\n([\s\S]*?)\n\tend",
            source,
        )
        if not match:
            raise AssertionError(f"method not found: {name}")
        params = [p.strip().split()[-1] for p in match[1].split(",") if p.strip()]
        body = match[2]
        lua.execute(
            f"{target}.{name}=function(self,{','.join(params)})\n{body}\nend".replace(
                "self,)", "self)"
            )
        )


def make_runtime():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        log=function(...) end
        log_warning=function(...) end
        isvalid=function(value) return value ~= nil end
        _UtilLogic={ServerElapsedSeconds=1,ElapsedSeconds=1,RandomDouble=function() return 0 end}
        _UserService={LocalPlayer=nil,GetUserEntityByUserId=function() return nil end}
        Voyage={_T={},voyageByPlayer={}}
        TestService={_T={sessions={},pendingByPlayer={},projectionSerial=0},published=0}
        TestService.PublishBattleSnapshot=function(self,id,state) self.published=self.published+1 end
        Voyage.PublishSnapshot=function(self,id,state) self.productionPublished=(self.productionPublished or 0)+1 end
        Voyage.PersistSettledVoyage=function(self,id,state,port) self.persisted=true return true end
        _GVBattleTestService=TestService
        _GreatVoyageVoyageState=Voyage
        _GreatVoyageVoyageData={CopyCargo=function() return {lots={}} end}
        _GreatVoyageEncounterData={GetProjectileFlightSeconds=function(self,sx,sy,ex,ey) local dx,dy=ex-sx,ey-sy; return math.sqrt(dx*dx+dy*dy)/12 end,
            GetBattleProjectionPosition=function(self,uid,elapsed)
            local phase=uid or 1
            local x=0.24+math.sin(elapsed*(0.48+(phase%5)*0.06)+phase*2.399)*0.10+math.sin(elapsed*1.13+phase*0.71)*0.035
            local y=0.50+math.sin(elapsed*(0.37+(phase%7)*0.04)+phase*1.618)*0.17+math.sin(elapsed*0.91+phase*0.37)*0.055
            return {x=-9.6+19.2*x,y=-5.4+10.8*y}
        end}
    """)
    bind(lua, "Voyage", STATE, [
        "RefreshBattleRoster", "ClaimMonsterBounty", "SettleMonsterBounties",
        "AdvanceAirBattle", "FinalizeAirBattle", "ApplyShipDamage",
        "BeginAirBattle", "AdvanceVoyage",
    ])
    bind(lua, "TestService", SERVICE, ["ReceiveSnapshot", "RequestStart", "RequestExit", "RequestRestart", "CountSessions", "CleanupAllSessions"])
    return lua, lua.globals().Voyage, lua.globals().TestService


def fixture(lua, mode=True, hull=100, damage=100):
    lua.execute("""
        function makeFixture(testMode,hull,damage)
            local state={playerId='captain',testMode=testMode,status=testMode and 'testing' or 'sailing',
                pendingBounty=0,bountyCredit=0,money=900,economyRevision=0,shipRevision=0,
                cargo={quantity=7,lots={{id='tea',quantity=7}}},ship={id='small_sampan',tier=0,
                hull=hull,maxHull=hull,shield=0,maxShield=0,armor=0,maxArmor=0,cannonMultiplier=1,
                stats={}}}
            local battle={id='fixture',phase='active',outcome='',settled=false,airspaceId='open_sea',
                enemies={{uid=1,id='mob/1',name='測試怪',hp=12,maxHp=12,damage=2,interval=2,
                bounty=500,claimed=false,active=false}},kills=0,bounty=0,screenLimit=1,
                playerDamage=damage,playerAttackIntervalSeconds=1,flightSeconds=0.6,
                nextPlayerAttackAt=1,playerShotSequence=0,enemyShotSequence=0}
            state.airBattle=battle
            return state,battle
        end
    """)
    return lua.globals().makeFixture(mode, hull, damage)


class BattleTestSandboxTests(unittest.TestCase):
    def test_detached_test_kill_counts_without_claiming_reward(self):
        lua, voyage, _ = make_runtime()
        state, battle = fixture(lua)
        battle.enemies[1].hp = 0
        killed = voyage.ClaimMonsterBounty(voyage, state, battle, battle.enemies[1])
        self.assertTrue(killed)
        self.assertEqual(battle.kills, 1)
        self.assertEqual(battle.bounty, 500)
        self.assertEqual(state.pendingBounty, 0)
        self.assertIsNone(voyage.voyageByPlayer["captain"])

    def test_test_sink_never_clears_cargo_or_persists_assets(self):
        lua, voyage, _ = make_runtime()
        state, battle = fixture(lua, mode=True, hull=0)
        voyage.FinalizeAirBattle(voyage, "captain", state, battle, "sunk", 2)
        self.assertEqual(battle.phase, "sunk")
        self.assertEqual(state.status, "test_complete")
        self.assertEqual(state.cargo.quantity, 7)
        self.assertEqual(state.money, 900)
        self.assertFalse(bool(voyage.persisted))
        self.assertIsNone(voyage.voyageByPlayer["captain"])

    def test_production_tick_updates_private_projection_only_for_test_state(self):
        lua, voyage, service = make_runtime()
        state, battle = fixture(lua, damage=100)
        voyage.RefreshBattleRoster(voyage, battle, 0)
        for now in (1, 2):
            voyage.AdvanceAirBattle(voyage, "captain", state, now)
        self.assertGreater(service.published, 0)
        self.assertFalse(bool(voyage.productionPublished))
        self.assertEqual(state.pendingBounty, 0)

    def test_production_initializer_honors_exact_sandbox_wave_size(self):
        lua, voyage, service = make_runtime()
        lua.execute("""
            _GreatVoyageEncounterData={
                DrawWave=function(self,prepared)
                    local out={}
                    for i=1,prepared.countMin do
                        table.insert(out,{packId='mob/'..i,name='mob'..i,maxHp=12,
                            attackDamage=2,attackIntervalSeconds=2,bounty=500,
                            animationRuid='animation'})
                    end
                    return out
                end,
                GetCombatProfile=function() return {cannonDamage=20,cannonInterval=1,
                    critChance=0.05,critMultiplier=1.5} end,
                GetPlayerHitChance=function() return 0.9 end
            }
            _GreatVoyageVoyageData.GetShipById=function() return {tier=0} end
            TestService.PublishBattleSnapshot=function(self,id,state)
                self.published=self.published+1
                self.waveTotal=#state.airBattle.enemies
            end
            testState={playerId='captain',testMode=true,status='testing',voyageSequence=2,
                airBattleCount=0,preparedEncounter={countMin=6,countMax=6,screenLimit=2},
                ship={id='small_sampan',tier=0,cannonMultiplier=1,stats={}},
                encounterCargoValue=0}
        """)
        state = lua.globals().testState
        voyage.BeginAirBattle(voyage, "captain", state, lua.eval("{airspaceId='open_sea',shortName='test'}"), 1, 1)
        self.assertEqual(service.waveTotal, 6)
        self.assertEqual(state.airBattle.screenLimit, 2)
        self.assertEqual(service.published, 1)
        self.assertFalse(bool(voyage.productionPublished))

    def test_sandbox_three_second_preroll_delays_both_initial_attacks(self):
        lua, voyage, _ = make_runtime()
        lua.execute("""
            _GreatVoyageEncounterData={
                DrawWave=function() return {{packId='mob/1',name='mob1',maxHp=100,
                    attackDamage=2,attackIntervalSeconds=1,bounty=0,animationRuid='animation'}} end,
                GetCombatProfile=function() return {cannonDamage=1,cannonInterval=1,
                    critChance=0,critMultiplier=1} end,
                GetPlayerHitChance=function() return 1 end,
                GetProjectileFlightSeconds=function(self,sx,sy,ex,ey) local dx,dy=ex-sx,ey-sy; return math.sqrt(dx*dx+dy*dy)/12 end,
                GetBattleProjectionPosition=function(self,uid,elapsed)
                    local phase=uid or 1
                    local x=0.24+math.sin(elapsed*(0.48+(phase%5)*0.06)+phase*2.399)*0.10+math.sin(elapsed*1.13+phase*0.71)*0.035
                    local y=0.50+math.sin(elapsed*(0.37+(phase%7)*0.04)+phase*1.618)*0.17+math.sin(elapsed*0.91+phase*0.37)*0.055
                    return {x=-9.6+19.2*x,y=-5.4+10.8*y}
                end
            }
            _GreatVoyageVoyageData.GetShipById=function() return {tier=0} end
            sandboxState={playerId='captain',testMode=true,status='testing',voyageSequence=1,
                airBattleCount=0,preparedEncounter={countMin=1,countMax=1,screenLimit=1},
                encounterCargoValue=0,hullDamage=0,shipRevision=0,
                ship={id='small_sampan',tier=0,cannonMultiplier=1,hull=100,maxHull=100,
                    shield=0,armor=0,stats={}}}
        """)
        state = lua.globals().sandboxState
        voyage.BeginAirBattle(voyage, "captain", state,
            lua.eval("{airspaceId='open_sea',shortName='test'}"), 1, 3)
        battle = state.airBattle
        self.assertEqual(battle.startedAt, 3)
        self.assertEqual(battle.nextPlayerAttackAt, 4)
        self.assertEqual(battle.enemies[1].nextAttackAt, 4)

        voyage.AdvanceAirBattle(voyage, "captain", state, 3.99)
        self.assertEqual(battle.playerShotSequence, 0)
        self.assertEqual(battle.enemyShotSequence, 0)
        self.assertEqual(state.ship.hull, 100)

        voyage.AdvanceAirBattle(voyage, "captain", state, 4)
        self.assertEqual(battle.playerShotSequence, 1)
        self.assertEqual(battle.enemyShotSequence, 1)
        self.assertEqual(state.ship.hull, 100)
        impact_at = battle.enemies[1].impactAt
        self.assertGreater(impact_at, 4.61)
        voyage.AdvanceAirBattle(voyage, "captain", state, impact_at - 0.001)
        self.assertEqual(state.ship.hull, 100)
        voyage.AdvanceAirBattle(voyage, "captain", state, impact_at)
        self.assertLess(state.ship.hull, 100)

    def test_paused_voyage_advance_does_not_progress(self):
        lua, voyage, _ = make_runtime()
        lua.execute("""
            local paused={status='sailing',battleTestPaused=true,lastAdvanceAt=0,
                route={distance=100},elapsedSailingSeconds=0,distanceTravelled=0}
            Voyage.GetOrCreateState=function() return paused end
            Player={CurrentMapName='map_airship_deck'}
            _UserService.GetUserEntityByUserId=function() return Player end
            senderUserId='captain'
            pausedState=paused
        """)
        voyage.AdvanceVoyage(voyage, 100)
        self.assertEqual(lua.globals().pausedState.elapsedSailingSeconds, 0)
        self.assertEqual(lua.globals().pausedState.lastAdvanceAt, 1)

    def test_snapshot_rejects_another_players_sandbox_projection(self):
        lua, _, service = make_runtime()
        lua.execute("""
            _UserService.LocalPlayer={PlayerComponent={UserId='captain'}}
        """)
        service.ReceiveSnapshot(service, True, False, lua.table_from({"id": "forest"}),
            lua.table_from({"id": "battle"}), lua.table_from({"total": 3}),
            "active", "other-captain")
        self.assertFalse(bool(service.active))
        service.ReceiveSnapshot(service, True, False, lua.table_from({"id": "forest"}),
            lua.table_from({"id": "battle"}), lua.table_from({"total": 3}),
            "active", "captain")
        self.assertTrue(bool(service.active))
        self.assertEqual(service.clientShip.id, "forest")
        self.assertEqual(service.clientAirBattle.id, "battle")
        self.assertEqual(service.clientWave.total, 3)

    def test_duplicate_start_resends_active_projection_without_clearing_it(self):
        lua, _, service = make_runtime()
        lua.execute("""
            _UserService.GetUserEntityByUserId=function() return {
                PlayerComponent={},TransformComponent={}
            } end
            _GVCannonShipCatalog={GetShipIds=function() return {'small_sampan'} end}
            _GreatVoyageVoyageData.GetShipById=function() return {tier=0} end
            senderUserId='captain'
            activeState={testMode=true,airBattle={phase='active'}}
            TestService._T.sessions.captain={state=activeState}
            TestService.resendCount=0
            TestService.clearCount=0
            TestService.PublishBattleSnapshot=function(self,id,state)
                self.resendCount=self.resendCount+1
                self.lastState=state
            end
            TestService.SendStatus=function(self,id,active,loading,ship,battle,wave,message)
                self.clearCount=self.clearCount+1
            end
        """)
        service.RequestStart(service, "small_sampan", 4)
        self.assertEqual(service.resendCount, 1)
        self.assertEqual(service.lastState.testMode, True)
        self.assertEqual(service.clearCount, 0)

    def test_restart_cooldown_does_not_rebuild_wave(self):
        lua, _, service = make_runtime()
        lua.execute("""
            _UtilLogic.ServerElapsedSeconds=10
            senderUserId='captain'
            _UserService.GetUserEntityByUserId=function() return {CurrentMapName='map_battle_test'} end
            TestService._T.sessions.captain={lastRestartAt=9,state={testMode=true}}
            TestService.published=0
            TestService.built=0
            TestService.PublishBattleSnapshot=function(self,id,state) self.published=self.published+1 end
            TestService.BuildBattle=function(self,id,session,player) self.built=self.built+1 end
        """)
        service.RequestRestart(service)
        self.assertEqual(service.published, 1)
        self.assertEqual(service.built, 0)

    def test_exit_without_session_sends_inactive_status_to_clear_loading(self):
        lua, _, service = make_runtime()
        lua.execute("""
            senderUserId='captain'
            TestService._T.sessions.captain=nil
            TestService.lastStatus=nil
            TestService.SendStatus=function(self,id,active,loading,ship,battle,wave,message)
                self.lastStatus={active=active,loading=loading,message=message}
            end
        """)
        service.RequestExit(service)
        status = service.lastStatus
        self.assertFalse(bool(status.active))
        self.assertFalse(bool(status.loading))
        self.assertIn("沒有進行中的測試戰鬥", status.message)

    def test_snapshot_wave_received_at_uses_client_clock(self):
        lua, _, service = make_runtime()
        lua.execute("""
            _UserService.LocalPlayer={PlayerComponent={UserId='captain'}}
            _UtilLogic.ElapsedSeconds=23.5
        """)
        wave = lua.table_from({"total": 2, "receivedAt": -100})
        service.ReceiveSnapshot(service, True, False, lua.table(), lua.table(), wave,
            "測試中", "captain")
        self.assertEqual(service.clientWave.receivedAt, 23.5)

    def test_teardown_releases_sessions_without_restoring_map(self):
        source = SERVICE.read_text(encoding="utf-8")
        self.assertIn("self:CleanupAllSessions(false)", source)
        self.assertIn('Vector2(-1.98, -1.30)', source)

    def test_start_clamps_enemy_count_to_supported_range(self):
        lua, _, service = make_runtime()
        lua.execute("""
            senderUserId='captain'
            _UserService.GetUserEntityByUserId=function() return {
                PlayerComponent={},TransformComponent={}
            } end
            _GVCannonShipCatalog={GetShipIds=function() return {'small_sampan'} end}
            _GreatVoyageVoyageData.GetShipById=function() return {tier=0} end
            TestService.CountSessions=function() return 0 end
            TestService.CreateSession=function(self,id,shipId,count,player,restart)
                self.acceptedCount=count
            end
        """)
        service.RequestStart(service, "small_sampan", 99)
        self.assertEqual(service.acceptedCount, 16)
        service.RequestStart(service, "small_sampan", 0)
        self.assertEqual(service.acceptedCount, 1)

    def test_start_rejects_when_active_session_cap_is_reached(self):
        lua, _, service = make_runtime()
        lua.execute("""
            senderUserId='captain'
            _UserService.GetUserEntityByUserId=function() return {
                PlayerComponent={},TransformComponent={}
            } end
            _GVCannonShipCatalog={GetShipIds=function() return {'small_sampan'} end}
            _GreatVoyageVoyageData.GetShipById=function() return {tier=0} end
            TestService.CountSessions=function() return 4 end
            TestService.SendStatus=function(self,id,active,loading,ship,battle,wave,message)
                self.lastMessage=message
            end
            TestService.createCalls=0
            TestService.CreateSession=function(self) self.createCalls=self.createCalls+1 end
        """)
        service.RequestStart(service, "small_sampan", 3)
        self.assertEqual(service.createCalls, 0)
        self.assertIn("忙碌", service.lastMessage)

    def test_teardown_clears_sessions_without_player_rpc_or_restore(self):
        lua, _, service = make_runtime()
        lua.execute("""
            paused={battleTestPaused=true,lastAdvanceAt=0}
            Voyage.voyageByPlayer.captain=paused
            TestService._T.sessions.captain={pausedVoyage=paused}
            TestService.CleanupSession=function() error('normal cleanup path must not run') end
            TestService.SendStatus=function() error('teardown must not send a player RPC') end
            _UtilLogic.ServerElapsedSeconds=42
        """)
        service.CleanupAllSessions(service, False)
        self.assertFalse(bool(lua.globals().paused.battleTestPaused))
        self.assertEqual(lua.globals().paused.lastAdvanceAt, 42)
        self.assertIsNone(service._T.sessions.captain)

    def test_session_cap_counts_pending_reservations_without_double_counting(self):
        lua, _, service = make_runtime()
        lua.execute("""
            TestService._T.sessions.a={}
            TestService._T.pendingByPlayer.a=true
            TestService._T.pendingByPlayer.b=true
        """)
        self.assertEqual(service.CountSessions(service), 2)


if __name__ == "__main__":
    unittest.main()
