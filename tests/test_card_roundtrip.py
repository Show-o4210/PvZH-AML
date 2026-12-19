"""Strict CardModel regression. Run --cards FILE against a matching local 650-card table."""
import copy
import json
from pathlib import Path
import sys
import unittest

EDITOR = Path(__file__).resolve().parents[1] / "tools/card-editor"
TABLE = EDITOR / "data/card_data_5.json"
sys.path.insert(0, str(EDITOR))
try:
    from card_model import CardModel
    from constants import build_type_str, parse_type_str
finally:
    sys.path.pop(0)


def strict(value):
    # Compare independently of the editor's dirty check. Includes 1 / 1.0 / true.
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def components(card):
    return card["entity"]["components"]


def sample():
    m = CardModel()
    m.guid = 77
    m.logic_subtypes = [27, 0]
    m.display_subtypes = ["Fruit", "Peashooter"]
    m.logic_tags = ["1. keep", "🧩，", "1. keep"]
    m.display_tags = ["name"]
    m.components_abilities = {"Armor": 2, "Untrickable": 1}
    m.triggered_abilities = [{"g": 564, "vt": 4, "va": 0, "unknown": None}]
    m.logic_entities = [{
        "extra": [{"节点": [False, None, 0, 1.0]}],
        "components": [
            {"$type": build_type_str("DamageEffectDescriptor"), "$data": {"DamageAmount": 4,
             "future": [None, False, {"x": 2**90}]}, "version": 3},
            {"$type": "Future.Query", "$data": None, "other": 5},
            {"$type": "Future.DamageEffectDescriptor", "$data": {"DamageAmount": None}},
            {},
            {"$type": build_type_str("PrimaryTargetFilter"), "$data": {"Query": None}},
        ],
    }]
    card = m.generate_json_dict()["77"]
    card["special_abilities"] = ["Unknown", "Overshoot", "Overshoot", "Armor"]
    card["setAndRarityKey"] = None
    card["set"] = "Future Edition"
    card["usable"] = False
    card["future"] = {"a": [False, 0, 0.0, [], {}, None, "中😀é"]}
    del card["craftingSell"]
    components(card).insert(1, {"$type": "Future.Version", "$data": {"v": 0}})
    components(card).append({"$type": "Future.Version", "$data": None})
    return card


def one(card, name):
    item, = [c for c in components(card) if parse_type_str(c["$type"]) == name]
    return item["$data"]


class CardRoundTrip(unittest.TestCase):
    def verify(self, model, expected):
        result = model.generate_json_dict()
        self.assertEqual(strict(result), strict({str(model.guid): expected}))
        again = CardModel.from_json(result[str(model.guid)])
        self.assertEqual(strict(again.generate_json_dict()), strict(result))
        self.assertEqual(strict(model.generate_json_dict()), strict(result))

    def test_complete_table(self):
        cards = json.loads(TABLE.read_text("utf-8-sig"))
        self.assertEqual(len(cards), 650)
        for guid, card in cards.items():
            with self.subTest(guid=guid):
                snapshot = strict(card)
                model = CardModel.from_json(card)
                self.assertEqual(str(model.guid), guid)
                model.sync_display_abilities()
                self.verify(model, card)
                self.assertEqual(strict(card), snapshot)

    def test_stats_on_real_cards(self):
        cards = json.loads(TABLE.read_text("utf-8-sig"))
        for attr, name, field in (("cost", "SunCost", "SunCostValue"),
                                  ("attack", "Attack", "AttackValue"),
                                  ("health", "Health", "MaxHealth")):
            total = 0
            for guid, card in cards.items():
                if not any(parse_type_str(c["$type"]) == name for c in components(card)):
                    continue
                with self.subTest(guid=guid, stat=attr):
                    model = CardModel.from_json(card)
                    expected = copy.deepcopy(card)
                    expected["display" + name] += 1
                    one(expected, name)[field]["BaseValue"] += 1
                    setattr(model, attr, getattr(model, attr) + 1)
                    self.verify(model, expected)
                    total += 1
            self.assertEqual(total, {"cost": 650, "attack": 378, "health": 415}[attr])

    def test_unknown_data_and_detached_copies(self):
        card = sample()
        expected = copy.deepcopy(card)
        m = CardModel.from_json(card)
        card["future"]["a"].clear()
        m.generate_json_dict()["77"]["future"].clear()
        self.verify(m, expected)
        m.logic_entities[0]["extra"][0]["节点"][0] = 0
        self.assertIs(one(card, "EffectEntitiesDescriptor")["entities"][0]["extra"][0]["节点"][0], False)
        one(expected, "EffectEntitiesDescriptor")["entities"][0]["extra"][0]["节点"][0] = 0
        self.verify(m, expected)

    def test_counter_preserves_metadata_and_rejects_ambiguous_edits(self):
        card = sample()
        counter = one(card, "Untrickable")["Counters"]["Counters"]
        counter[0].update(SourceId=999, Duration=8, note={})
        m = CardModel.from_json(card)
        m.components_abilities["Untrickable"] = 2
        expected = copy.deepcopy(card)
        one(expected, "Untrickable")["Counters"]["Counters"][0]["Value"] = 2
        self.verify(m, expected)
        counter.append({"Value": 1})
        m = CardModel.from_json(card)
        self.verify(m, card)
        m.components_abilities["Untrickable"] = 2
        with self.assertRaisesRegex(ValueError, "counter"):
            m.generate_json_dict()

    def test_explicit_clear_vs_delete(self):
        card = sample()
        one(card, "Tags")["future"] = 1
        m = CardModel.from_json(card)
        m.logic_tags.clear()
        expected = copy.deepcopy(card)
        one(expected, "Tags")["tags"] = []
        self.verify(m, expected)
        index = next(i for i, c in enumerate(components(card)) if parse_type_str(c["$type"]) == "Tags")
        m.remove_component(index)
        del components(expected)[index]
        self.verify(m, expected)

    def test_duplicates_and_indexed_edits(self):
        card = sample()
        duplicate = {"$type": build_type_str("Attack"), "$data": {"AttackValue": {"BaseValue": 9}}}
        components(card).append(duplicate)
        m = CardModel.from_json(card)
        m.attack += 1
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            m.generate_json_dict()
        m = CardModel.from_json(card)
        expected = copy.deepcopy(card)
        m.remove_component(1)
        del components(expected)[1]
        m.append_component({"$type": "Future.Third", "$data": {"x": None}})
        components(expected).append({"$type": "Future.Third", "$data": {"x": None}})
        self.verify(m, expected)
        with self.assertRaises(ValueError):
            m.remove_component(0)
        self.verify(m, expected)

    def test_grants_and_labels(self):
        card = sample()
        expected = copy.deepcopy(card)
        m = CardModel.from_json(card)
        m.components_abilities["Armor"] = 7
        one(expected, "Armor")["ArmorAmount"]["BaseValue"] = 7
        m.triggered_abilities[0]["va"] = 3
        one(expected, "GrantedTriggeredAbilities")["a"][0]["va"] = 3
        self.verify(m, expected)
        m.triggered_abilities.append({"g": 562})
        one(expected, "GrantedTriggeredAbilities")["a"].append({"g": 562})
        expected["special_abilities"].append("Repeater")
        self.verify(m, expected)
        del m.components_abilities["Armor"]
        expected["special_abilities"].remove("Armor")
        components(expected)[:] = [c for c in components(expected) if parse_type_str(c["$type"]) != "Armor"]
        self.verify(m, expected)

    def test_clone_text_and_subtypes(self):
        source = sample()
        m = CardModel.from_json(source)
        expected = copy.deepcopy(source)
        m.guid = one(expected, "Card")["Guid"] = 88
        self.verify(m, expected)
        m.set_and_rarity_key = expected["setAndRarityKey"] = "雪🌱"
        self.verify(m, expected)
        m.logic_subtypes = one(expected, "Subtypes")["subtypes"] = [0, 27, 99]
        m.display_subtypes = expected["subtypes"] = ["Peashooter", "Fruit", "Future"]
        self.verify(m, expected)
        self.assertEqual(one(source, "Card")["Guid"], 77)

    def test_identity_and_board_template(self):
        m = CardModel()
        m.base_id = "BoardAbility"
        card = m.generate_json_dict()[str(m.guid)]
        card["prefabName"] = "OtherBoard"
        card["displaySunCost"] = 5
        components(card).append({"$type": "Future.V2", "$data": []})
        loaded = CardModel.from_json(card)
        self.verify(loaded, card)
        expected = copy.deepcopy(card)
        loaded.cost = expected["displaySunCost"] = one(expected, "SunCost")["SunCostValue"]["BaseValue"] = 8
        self.verify(loaded, expected)
        with self.assertRaises(ValueError):
            CardModel.from_json(card, guid=55)
        with self.assertRaises(ValueError):
            CardModel.from_json({})
        self.assertEqual(CardModel.from_json({}, guid=77).generate_json_dict(), {"77": {}})

    def test_raw_flags_and_foreign_short_names(self):
        card = sample()
        components(card).insert(1, {"$type": "Future.Attack", "$data": {"AttackValue": {"BaseValue": 101}}})
        m = CardModel.from_json(card)
        m.attack = 9
        expected = copy.deepcopy(card)
        expected["displayAttack"] = components(expected)[3]["$data"]["AttackValue"]["BaseValue"] = 9
        self.verify(m, expected)
        for ability in ("Aquatic", "Teamup"):
            c = {"$type": build_type_str(ability), "$data": {}}
            for i in range(2):
                m.append_component(c)
                components(expected).append(c)
                expected["is" + ability] = True
                self.verify(m, expected)
            for i in range(2):
                m.remove_component(len(components(expected)) - 1)
                components(expected).pop()
                expected["is" + ability] = i == 0
                self.verify(m, expected)

    def test_toggle_and_restore_preserves_labels(self):
        for labels in (["Unknown", "Armor", "Unknown", "Overshoot"], [], ["Frenzy"]):
            card = sample()
            card["special_abilities"] = labels
            m = CardModel.from_json(card)
            del m.components_abilities["Armor"]
            m.components_abilities["Frenzy"] = True
            m.sync_display_abilities()
            del m.components_abilities["Frenzy"]
            m.components_abilities["Armor"] = 2
            self.verify(m, card)



if __name__ == "__main__":
    if sys.argv[1:2] == ["--cards"]:
        TABLE = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
