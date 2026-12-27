import re
import unittest
from pathlib import Path

from lupa import LuaRuntime


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "RootDesk/MyDesk/GreatVoyageVoyageData.mlua"
STATE_PATH = ROOT / "RootDesk/MyDesk/GreatVoyageVoyageState.mlua"
UI_PATH = ROOT / "RootDesk/MyDesk/UI/GreatVoyageAdventureController.mlua"

PORT_SHIPS = {
    "forest": "forest",
    "sky": "sky",
    "ludus": "gear",
    "nihal": "merchant",
    "maple": "maple",
    "lith": "lith",
    "ereve": "ereve",
    "rien": "rien",
    "leafre": "leafre",
    "edelstein": "edelstein",
    "herbtown": "herbtown",
    "crimson": "red",
    "aqua": "aqua",
}


def extract_method(source, name, owner):
    match = re.search(
        r"(?m)^\s*method\s+\w+\s+" + re.escape(name) + r"\s*\(([^\n]*)\)\s*\n",
        source,
    )
    if match is None:
        raise AssertionError(f"production method not found: {name}")
    end = re.search(r"(?m)^\tend\s*$", source[match.end():])
    if end is None:
        raise AssertionError(f"method end not found: {name}")
    parameters = re.sub(
        r"\b(?:any|integer|string|number|boolean|table|Entity)\s+(\w+)",
        r"\1",
        match.group(1),
    )
    body = source[match.end():match.end() + end.start()]
    return f"function {owner}:{name}({parameters})\n{body}\nend"


class PortShipOfferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data_source = DATA_PATH.read_text(encoding="utf-8")
        cls.state_source = STATE_PATH.read_text(encoding="utf-8")
        cls.ui_source = UI_PATH.read_text(encoding="utf-8")

    def make_runtime(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("data={}; state={}; controller={}")
        for name in ("GetShipCatalog", "GetShipById", "GetShipOfferForPort"):
            lua.execute(extract_method(self.data_source, name, "data"))
        for name in ("BuyShip", "SelectShip"):
            lua.execute(extract_method(self.state_source, name, "state"))
        for name in ("GetShipShopVisibleShips", "ChangeShipShopPage"):
            lua.execute(extract_method(self.ui_source, name, "controller"))
        lua.execute("""
            data.NormalizePortId = function(self, portId)
                if portId == "victoria" then return "sky" end
                return portId
            end
            data.GetPort = function(self, portId)
                if portId == "" or portId == "nautilus" then return nil end
                return { available = true }
            end
            state.testPortId = "sky"
            state.testAtShop = true
            state.testState = {
                status="idle", shipRequestInProgress=false, money=100000,
                economyRevision=0, shipRevision=0, hullDamage=0,
                ownedShips={}, cargo={quantity=0},
                activeShipId="small_sampan",
                ship={id="small_sampan", hull=100, maxHull=100, shield=20, armor=40, cargoCapacity=8, stats={}}
            }
            function state:GetOrCreateState(playerId) return self.testState end
            function state:GetVoyageSnapshot() return self.testState end
            function state:GetPortIdFromMap(mapName) return self.testPortId end
            function state:IsAtShop(player, portId) return self.testAtShop end
            function state:CompleteShipRequest(playerId, target, message)
                target.shipRequestInProgress = false
                target.shipRevision = (target.shipRevision or 0) + 1
                target.lastMessage = message
            end
            function state:CreateOwnedShip(definition)
                return {
                    id=definition.id, name=definition.name, hull=definition.maxHull,
                    maxHull=definition.maxHull, shield=definition.maxShield,
                    armor=definition.maxArmor, cargoCapacity=definition.cargoCapacity,
                    stats={}, slots={"","",""}
                }
            end
            function state:ReceiveTransactionFeedback(...) end
            function state:CalculateShipUpgrades(shipId, slots) return {} end
            function state:ApplyShipUpgrades(ship, upgrades) end
            function controller:RefreshShipShop() end
            function controller:GetVoyageSnapshot() return state.testState end
            _GreatVoyageVoyageData = data
            _GreatVoyageVoyageState = state
            _UserService = {
                GetUserEntityByUserId=function(self, userId)
                    return { CurrentMapName="map_sky_port" }
                end
            }
            senderUserId = "test-user"
            isvalid = function(value) return value ~= nil end
            log = function(...) end
        """)
        return lua

    def test_each_of_thirteen_ports_has_one_unique_t1_offer(self):
        lua = self.make_runtime()
        data = lua.globals().data
        seen = set()

        for port_id, expected_ship_id in PORT_SHIPS.items():
            offer = data.GetShipOfferForPort(data, port_id)
            self.assertIsNotNone(offer, port_id)
            self.assertEqual(offer.id, expected_ship_id)
            self.assertEqual(offer.tier, 1)
            self.assertEqual(offer.price, 50000)
            self.assertNotIn(offer.id, seen)
            seen.add(offer.id)
            self.assertEqual(data.GetShipById(data, offer.id).id, offer.id)

        self.assertEqual(len(seen), 13)
        self.assertIsNone(data.GetShipOfferForPort(data, "nautilus"))
        self.assertEqual(data.GetShipOfferForPort(data, "victoria").id, "sky")

    def test_server_buy_rejects_wrong_port_then_accepts_current_offer(self):
        lua = self.make_runtime()
        state = lua.globals().state
        runtime = state.testState

        state.BuyShip(state, "forest")
        self.assertEqual(runtime.money, 100000)
        self.assertIsNone(runtime.ownedShips["forest"])
        self.assertIn("沒有販售", runtime.lastMessage)

        state.BuyShip(state, "sky")
        self.assertEqual(runtime.money, 50000)
        self.assertEqual(runtime.ownedShips["sky"].id, "sky")
        self.assertIn("購買", runtime.lastMessage)

    def test_owned_ship_can_be_selected_at_another_ports_shop(self):
        lua = self.make_runtime()
        state = lua.globals().state
        runtime = state.testState
        runtime.ownedShips["forest"] = lua.eval(
            "{id='forest',name='森芽號',hull=120,maxHull=120,shield=24,armor=48,cargoCapacity=8,stats={}}"
        )
        state.testPortId = "sky"
        state.SelectShip(state, "forest")

        self.assertEqual(runtime.activeShipId, "forest")
        self.assertEqual(runtime.ship.id, "forest")
        self.assertIn("已啟用", runtime.lastMessage)

    def test_shop_list_keeps_all_owned_ships_and_only_adds_current_offer(self):
        lua = self.make_runtime()
        controller = lua.globals().controller
        state = lua.globals().state.testState
        controller.currentPortId = "sky"
        state.ownedShips["small_sampan"] = lua.eval("{id='small_sampan'}")
        state.ownedShips["forest"] = lua.eval("{id='forest'}")

        visible = controller.GetShipShopVisibleShips(controller)
        ids = [visible[index].id for index in range(1, len(visible) + 1)]
        self.assertEqual(ids, ["small_sampan", "forest", "sky"])

        for ship_id in PORT_SHIPS.values():
            state.ownedShips[ship_id] = lua.eval("{id='x'}")
        visible = controller.GetShipShopVisibleShips(controller)
        ids = [visible[index].id for index in range(1, len(visible) + 1)]
        self.assertEqual(len(ids), 14)
        self.assertEqual(len(set(ids)), 14)
        self.assertIn("small_sampan", ids)
        self.assertTrue(set(PORT_SHIPS.values()).issubset(set(ids)))

    def test_qe_page_handler_reaches_owned_fleet_past_five_cards(self):
        lua = self.make_runtime()
        controller = lua.globals().controller
        state = lua.globals().state.testState
        controller.modalType = "ship_shop"
        controller.shipShopPanel = lua.eval("{Enable=true}")
        controller.currentMapName = "map_sky_port"
        controller.currentPortId = "sky"
        controller.shipShopCatalogPage = 1
        for ship_id in ["small_sampan", *PORT_SHIPS.values()]:
            state.ownedShips[ship_id] = lua.eval("{id='owned'}")

        controller.ChangeShipShopPage(controller, 1)
        self.assertEqual(controller.shipShopCatalogPage, 2)
        self.assertEqual(controller.selectedShipId, "sky")
        controller.ChangeShipShopPage(controller, 1)
        self.assertEqual(controller.shipShopCatalogPage, 3)
        self.assertIsNotNone(controller.selectedShipId)

    def test_qe_page_handler_is_inert_when_shop_is_hidden_or_test_range_is_active(self):
        lua = self.make_runtime()
        controller = lua.globals().controller
        controller.modalType = "ship_shop"
        controller.shipShopPanel = lua.eval("{Enable=false}")
        controller.currentMapName = "map_sky_port"
        controller.shipShopCatalogPage = 1
        controller.ChangeShipShopPage(controller, 1)
        self.assertEqual(controller.shipShopCatalogPage, 1)

        controller.shipShopPanel.Enable = True
        controller.currentMapName = "map_cannon_test_range"
        controller.ChangeShipShopPage(controller, 1)
        self.assertEqual(controller.shipShopCatalogPage, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
