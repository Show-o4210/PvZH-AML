# card_model.py
from copy import deepcopy
import uuid
import config
from typing import Dict, Any, List
from constants import (
    build_type_str, parse_type_str, COMP_ABILITY_MAP,
    TRIGGERED_ABILITY_GUIDS, DUAL_TRACK_ABILITIES,
)
from core_utils import safe_get, same_json


def _root_name(type_name):
    """Do not bind a future component by a coincidental short name."""
    if not isinstance(type_name, str):
        return ""
    full_name = type_name.split(",")[0].strip()
    short = parse_type_str(full_name)
    if full_name in (short, "PvZCards.Engine.Components." + short):
        return short
    return ""


class CardModel:
    def __init__(self):
        """完全干净的初始化状态"""
        self._source = None
        self._initial = {}
        self._linked = []
        self._display_base = []
        self._last_display = []
        self._last_linked = []
        self.guid = 900000001
        self.prefab_name = str(uuid.uuid4())
        self._new_prefab = self.prefab_name
        self.base_id = "Base"
        self.faction = "Plants"
        self.color = "Guardian"
        self.rarity_key = 4
        self.set_name = "Gold"
        self.set_and_rarity_key = "ShowCheer"
        self.crafting_buy = 50
        self.crafting_sell = 15

        self.cost = 1
        self.has_attack = True
        self.has_health = True
        self.attack = 1
        self.health = 1

        self.ignore_deck_limit = False
        self.is_power = False
        self.is_primary_power = False

        self.is_trick = False
        self.is_surprise = False
        self.is_environment = False
        self.is_board_ability = False

        self.logic_subtypes = []
        self.display_subtypes = []
        self.logic_tags = []
        self.display_tags = []

        self.components_abilities = {}
        self.triggered_abilities = []
        self.root_special_abilities = []
        self.logic_entities = []

        self.subtype_affinities = []
        self.subtype_affinity_weights = []
        self.tag_affinities = []
        self.tag_affinity_weights = []
        self.card_affinities = []
        self.card_affinity_weights = []

    def _create_counter_component(self, type_name: str, value: int = 0) -> Dict[str, Any]:
        """构建底层计数器结构"""
        return {
            "$type": build_type_str(type_name),
            "$data": {
                "Counters": {
                    "IsPersistent": True,
                    "Counters": [{"SourceId": -1, "Duration": 0, "Value": value}]
                }
            }
        }

    def _ability_labels(self):
        labels = [key for key in self.components_abilities if key in DUAL_TRACK_ABILITIES]
        for item in self.triggered_abilities or []:
            if not isinstance(item, dict):
                continue
            if item.get("g") == TRIGGERED_ABILITY_GUIDS["DoubleStrike"]:
                labels.append("Repeater")
            elif item.get("g") == TRIGGERED_ABILITY_GUIDS["Overshoot"]:
                labels.append("Overshoot")
        return labels

    def sync_display_abilities(self):
        """Only synchronize transitions. Keep unrelated, duplicate and custom labels in order."""
        current = list(dict.fromkeys(self._ability_labels()))
        if not same_json(self.root_special_abilities, self._last_display):
            # A direct edit of the display list becomes the new manual baseline.
            self._display_base = deepcopy(self.root_special_abilities)
            self._linked = self._last_linked
        labels = deepcopy(self._display_base)
        for key in self._linked:
            if key not in current and key in labels:
                labels.remove(key)
        for key in current:
            if key not in self._linked and key not in labels:
                labels.append(key)
        self.root_special_abilities = labels
        self._last_display = deepcopy(labels)
        self._last_linked = current

    def _generate_board_ability_dict(self) -> Dict[str, Any]:
        """场景能力固定模板"""
        components = [
            {"$type": build_type_str("Card"), "$data": {"Guid": self.guid}},
            {"$type": build_type_str("BoardAbility"), "$data": {}},
            {"$type": build_type_str("SunCost"), "$data": {"SunCostValue": {"BaseValue": 0}}},
            {"$type": build_type_str("Rarity"), "$data": {"Value": "R1"}}
        ]

        if self.logic_entities:
            components.append({
                "$type": build_type_str("EffectEntitiesDescriptor"),
                "$data": {"entities": self.logic_entities}
            })

        entity_data = {
            "entity": {"components": components},
            "prefabName": "BoardAbilityView",
            "baseId": "BasePlantOneTimeEffect",
            "color": "0",
            "set": "Board",
            "rarity": 0,
            "setAndRarityKey": None,
            "displayHealth": 0,
            "displayAttack": 0,
            "displaySunCost": 0,
            "faction": "All",
            "ignoreDeckLimit": False,
            "isPower": False,
            "isPrimaryPower": False,
            "isFighter": False,
            "isEnv": False,
            "isAquatic": False,
            "isTeamup": False,
            "subtypes": [],
            "tags": [],
            "subtype_affinities": [],
            "subtype_affinity_weights": [],
            "tag_affinities": [],
            "tag_affinity_weights": [],
            "card_affinities": [],
            "card_affinity_weights": [],
            "usable": True,
            "special_abilities": []
        }
        # The template supplies defaults only. Keep explicit choices on new board cards.
        defaults = CardModel()
        defaults.prefab_name = self._new_prefab
        fixed = {"guid", "base_id", "has_attack", "has_health", "is_board_ability", "logic_entities"}
        changed = {k for k, v in vars(defaults).items() if not k.startswith("_")
                   and k not in fixed and not same_json(v, getattr(self, k))}
        if changed:
            self._patch_fields(entity_data, changed)
        return {str(self.guid): entity_data}

    def _ability_components(self, abilities):
        components = []
        for ability_key, param_val in abilities.items():
            if ability_key in ["Multishot", "AttacksInAllLanes", "PlaysFaceDown"]:
                components.append({"$type": build_type_str(ability_key), "$data": {}})
            elif ability_key == "SplashDamage":
                components.append({
                    "$type": build_type_str("SplashDamage"),
                    "$data": {"DamageAmount": param_val}
                })
            elif ability_key in ["Aquatic", "Truestrike", "Strikethrough", "Deadly", "Frenzy"]:
                components.append(self._create_counter_component(ability_key, 0))
            elif ability_key == "AttackOverride":
                components.append(self._create_counter_component(ability_key, 2))
            elif ability_key == "Untrickable":
                components.append(self._create_counter_component(ability_key, param_val))
            elif ability_key == "Armor":
                components.append({
                    "$type": build_type_str("Armor"),
                    "$data": {"ArmorAmount": {"BaseValue": param_val}}
                })
            elif ability_key == "Teamup":
                components.append(self._create_counter_component("Teamup", 0))
                if param_val is True:
                    components.append({"$type": build_type_str("CreateInFront"), "$data": {}})
            else:
                raise ValueError(f"Unknown ability {ability_key}")
        return components

    def _new_card(self) -> Dict[str, Any]:
        """序列化：Model -> JSON Dict"""
        if self.base_id == "BoardAbility":
            return self._generate_board_ability_dict()

        rarity_info = config.RARITIES.get(self.rarity_key, {"value": "R0"})

        # 固定顺序组装，避免 insert 导致仅血量时顺序错乱
        components: List[Dict[str, Any]] = [
            {"$type": build_type_str("Card"), "$data": {"Guid": self.guid}},
        ]
        if self.has_attack:
            components.append({
                "$type": build_type_str("Attack"),
                "$data": {"AttackValue": {"BaseValue": self.attack}}
            })
        if self.has_health:
            components.append({
                "$type": build_type_str("Health"),
                "$data": {"MaxHealth": {"BaseValue": self.health}, "CurrentDamage": 0}
            })
        components.append({
            "$type": build_type_str("SunCost"),
            "$data": {"SunCostValue": {"BaseValue": self.cost}}
        })
        components.append({"$type": build_type_str(self.faction), "$data": {}})
        components.append({
            "$type": build_type_str("Rarity"),
            "$data": {"Value": rarity_info["value"]}
        })

        if self.logic_subtypes:
            components.append({
                "$type": build_type_str("Subtypes"),
                "$data": {"subtypes": self.logic_subtypes}
            })
        if self.logic_tags:
            components.append({
                "$type": build_type_str("Tags"),
                "$data": {"tags": self.logic_tags}
            })

        if self.is_trick:
            components.append({"$type": build_type_str("Burst"), "$data": {}})
        if self.is_surprise:
            components.append({"$type": build_type_str("Surprise"), "$data": {}})
        if self.is_board_ability:
            components.append({"$type": build_type_str("BoardAbility"), "$data": {}})
        if self.is_environment:
            components.append({"$type": build_type_str("Environment"), "$data": {}})
        if self.is_power:
            components.append({"$type": build_type_str("Superpower"), "$data": {}})
        if self.is_primary_power:
            components.append({"$type": build_type_str("PrimarySuperpower"), "$data": {}})

        if self.triggered_abilities:
            components.append({
                "$type": build_type_str("GrantedTriggeredAbilities"),
                "$data": {"a": self.triggered_abilities}
            })

        components.extend(self._ability_components(self.components_abilities))

        if self.logic_entities:
            components.append({
                "$type": build_type_str("EffectEntitiesDescriptor"),
                "$data": {"entities": self.logic_entities}
            })

        entity_data = {
            "entity": {"components": components},
            "prefabName": self.prefab_name,
            "baseId": self.base_id,
            "color": self.color,
            "set": self.set_name,
            "rarity": self.rarity_key,
            "setAndRarityKey": self.set_and_rarity_key,
            "craftingBuy": self.crafting_buy,
            "craftingSell": self.crafting_sell,
            "displaySunCost": self.cost,
            "faction": self.faction,
            "ignoreDeckLimit": self.ignore_deck_limit,
            "isPower": self.is_power,
            "isPrimaryPower": self.is_primary_power,
            "isFighter": "OneTimeEffect" not in self.base_id and "Environment" not in self.base_id,
            "isEnv": "Environment" in self.base_id,
            "isAquatic": "Aquatic" in self.components_abilities,
            "isTeamup": "Teamup" in self.components_abilities,
            "subtypes": self.display_subtypes,
            "tags": self.display_tags,
            "subtype_affinities": self.subtype_affinities,
            "subtype_affinity_weights": self.subtype_affinity_weights,
            "tag_affinities": self.tag_affinities,
            "tag_affinity_weights": self.tag_affinity_weights,
            "card_affinities": self.card_affinities,
            "card_affinity_weights": self.card_affinity_weights,
            "usable": True,
            "special_abilities": self.root_special_abilities
        }

        if self.has_health:
            entity_data["displayHealth"] = self.health
        if self.has_attack:
            entity_data["displayAttack"] = self.attack

        return {str(self.guid): entity_data}

    @classmethod
    def from_json(cls, data: dict, *, guid=None) -> 'CardModel':
        """反向解析引擎"""
        if not isinstance(data, dict):
            raise ValueError("Expected a card object")
        instance = cls()
        instance._source = deepcopy(data)
        data = deepcopy(data)
        instance.prefab_name = data.get("prefabName", str(uuid.uuid4()))
        instance.base_id = data.get("baseId", "Base")
        instance.color = data.get("color", "Guardian")
        instance.set_name = data.get("set", "Gold")
        instance.rarity_key = data.get("rarity", 4)
        instance.set_and_rarity_key = data.get("setAndRarityKey", "Bloom_Common")
        instance.crafting_buy = data.get("craftingBuy", 50)
        instance.crafting_sell = data.get("craftingSell", 15)
        instance.cost = data.get("displaySunCost", 1)

        instance.faction = data.get("faction", "Plants")
        instance.ignore_deck_limit = data.get("ignoreDeckLimit", False)

        instance.is_power = data.get("isPower", False)
        instance.is_primary_power = data.get("isPrimaryPower", False)

        instance.display_subtypes = data.get("subtypes", []) or []
        instance.display_tags = data.get("tags", []) or []
        instance.root_special_abilities = list(data.get("special_abilities", []) or [])

        instance.subtype_affinities = data.get("subtype_affinities", [])
        instance.subtype_affinity_weights = data.get("subtype_affinity_weights", [])
        instance.tag_affinities = data.get("tag_affinities", [])
        instance.tag_affinity_weights = data.get("tag_affinity_weights", [])
        instance.card_affinities = data.get("card_affinities", [])
        instance.card_affinity_weights = data.get("card_affinity_weights", [])

        instance.has_attack, instance.has_health = False, False
        components = data.get("entity", {}).get("components", [])
        if not isinstance(components, list) or any(not isinstance(c, dict) for c in components):
            raise ValueError("Expected a component list")
        identities = [c for c in components if _root_name(c.get("$type")) == "Card"]
        if len(identities) > 1:
            raise ValueError("Ambiguous Card identity")
        if identities:
            identity = safe_get(identities[0], "$data", "Guid")
            if type(identity) is not int or (guid is not None and str(identity) != str(guid)):
                raise ValueError("Missing or inconsistent Card.Guid")
        elif guid is None:
            raise ValueError("Missing Card identity and project key")
        else:
            instance.guid = int(guid)

        # 两遍扫描：先收集标记类，避免 Teamup / CreateInFront 顺序问题
        has_teamup = False
        create_in_front = False

        for comp in components:
            ctype = comp.get("$type", "")
            cdata = comp.get("$data")
            if not isinstance(cdata, dict):
                cdata = {}
            comp_name = _root_name(ctype)

            if comp_name == "Card":
                instance.guid = cdata.get("Guid", instance.guid)
            elif comp_name == "Attack":
                instance.has_attack = True
                instance.attack = safe_get(cdata, "AttackValue", "BaseValue", default=1)
            elif comp_name == "Health":
                instance.has_health = True
                instance.health = safe_get(cdata, "MaxHealth", "BaseValue", default=1)
            elif comp_name == "SunCost":
                cost_val = safe_get(cdata, "SunCostValue", "BaseValue", default=None)
                if cost_val is not None:
                    instance.cost = cost_val
            elif comp_name == "Subtypes":
                instance.logic_subtypes = cdata.get("subtypes", []) or []
            elif comp_name == "Tags":
                instance.logic_tags = cdata.get("tags", []) or []
            elif comp_name == "EffectEntitiesDescriptor":
                instance.logic_entities = cdata.get("entities", []) or []
            elif comp_name == "Plants":
                instance.faction = "Plants"
            elif comp_name == "Zombies":
                instance.faction = "Zombies"
            elif comp_name == "Burst":
                instance.is_trick = True
            elif comp_name == "Surprise":
                instance.is_surprise = True
            elif comp_name == "Environment":
                instance.is_environment = True
            elif comp_name == "BoardAbility":
                instance.is_board_ability = True
            elif comp_name == "Superpower":
                instance.is_power = True
            elif comp_name == "PrimarySuperpower":
                instance.is_primary_power = True
            elif comp_name == "SplashDamage":
                instance.components_abilities["SplashDamage"] = cdata.get("DamageAmount", 1)
            elif comp_name == "Armor":
                instance.components_abilities["Armor"] = safe_get(
                    cdata, "ArmorAmount", "BaseValue", default=1
                )
            elif comp_name == "Untrickable":
                instance.components_abilities["Untrickable"] = safe_get(
                    cdata, "Counters", "Counters", 0, "Value", default=1
                )
            elif comp_name == "Teamup":
                has_teamup = True
            elif comp_name == "CreateInFront":
                create_in_front = True
            elif comp_name == "GrantedTriggeredAbilities":
                instance.triggered_abilities = cdata.get("a", []) or []
            elif comp_name in COMP_ABILITY_MAP:
                ability_key = COMP_ABILITY_MAP[comp_name]
                if ability_key not in ("SplashDamage", "Armor", "Untrickable", "Teamup"):
                    instance.components_abilities[ability_key] = True

        if has_teamup:
            instance.components_abilities["Teamup"] = bool(create_in_front)

        if instance.is_board_ability and instance.base_id == "BasePlantOneTimeEffect" and data.get("set") == "Board":
            instance.base_id = "BoardAbility"

        instance._linked = instance._last_linked = list(dict.fromkeys(instance._ability_labels()))
        instance._display_base = instance._last_display = deepcopy(instance.root_special_abilities)
        instance._initial = deepcopy({k: v for k, v in vars(instance).items()
                                      if not k.startswith("_")})
        return instance

    def generate_json_dict(self) -> Dict[str, Any]:
        """Only new cards use full templates. Existing cards patch a detached copy."""
        if type(self.guid) is not int or not 1 <= self.guid <= 2147483647:
            raise ValueError("Invalid card GUID")
        self.sync_display_abilities()
        if self._source is None:
            return deepcopy(self._new_card())
        card = deepcopy(self._source)
        changed = {key for key, value in self._initial.items()
                   if not same_json(value, getattr(self, key))}
        self._patch_fields(card, changed)
        return {str(self.guid): card}

    def _patch_fields(self, card, changed):
        fields = {
            "prefab_name": "prefabName", "color": "color", "set_name": "set",
            "set_and_rarity_key": "setAndRarityKey", "rarity_key": "rarity",
            "crafting_buy": "craftingBuy", "crafting_sell": "craftingSell",
            "ignore_deck_limit": "ignoreDeckLimit", "faction": "faction",
            "is_power": "isPower", "is_primary_power": "isPrimaryPower",
            "display_subtypes": "subtypes", "display_tags": "tags",
            "root_special_abilities": "special_abilities",
        }
        for key in changed:
            if key in fields or key.endswith(("_affinities", "_affinity_weights")):
                card[fields.get(key, key)] = deepcopy(getattr(self, key))

        components = ComponentList(card)
        if "guid" in changed:
            components.write("Card", ("Guid",), self.guid)
        if "cost" in changed:
            components.write("SunCost", ("SunCostValue", "BaseValue"), self.cost)
            card["displaySunCost"] = self.cost
        for attr, name, field in (("attack", "Attack", "AttackValue"), ("health", "Health", "MaxHealth")):
            enabled = "has_" + attr
            if {attr, enabled} & changed:
                if getattr(self, enabled):
                    value = getattr(self, attr)
                    components.write(name, (field, "BaseValue"), value,
                                     {"CurrentDamage": 0} if name == "Health" else {})
                    card["display" + name] = value
                elif enabled in changed:
                    components.remove(name)
                    card["display" + name] = 0
                else:
                    raise ValueError(f"Enable {name} before setting its value")

        if "rarity_key" in changed:
            if self.rarity_key not in config.RARITIES:
                raise ValueError("Unknown rarity")
            components.write("Rarity", ("Value",), config.RARITIES[self.rarity_key]["value"])
        if "faction" in changed:
            if self.faction not in config.FACTIONS:
                raise ValueError("Unknown faction")
            old = components.find("Plants", "Zombies")
            if old is None:
                components.add(self.faction)
            else:
                old["$type"] = old["$type"].replace(parse_type_str(old["$type"]), self.faction, 1)
        if "base_id" in changed:
            if "BoardAbility" in (self._initial["base_id"], self.base_id):
                raise ValueError("Create a new card to switch board templates")
            if self.base_id not in config.BASE_IDS:
                raise ValueError("Unknown baseId")
            card["baseId"] = self.base_id
            card["isFighter"] = "OneTimeEffect" not in self.base_id and "Environment" not in self.base_id
            card["isEnv"] = "Environment" in self.base_id
        for attr, name in (("is_trick", "Burst"), ("is_surprise", "Surprise"),
                           ("is_environment", "Environment"), ("is_power", "Superpower"),
                           ("is_primary_power", "PrimarySuperpower"), ("is_board_ability", "BoardAbility")):
            if attr in changed:
                components.toggle(name, getattr(self, attr))
                if attr == "is_environment":
                    card["isEnv"] = self.is_environment

        for attr, name, field in (("logic_tags", "Tags", "tags"),
                                  ("logic_subtypes", "Subtypes", "subtypes"),
                                  ("logic_entities", "EffectEntitiesDescriptor", "entities"),
                                  ("triggered_abilities", "GrantedTriggeredAbilities", "a")):
            if attr in changed:
                components.write(name, (field,), getattr(self, attr))

        if "components_abilities" in changed:
            self._patch_abilities(card, components)

    def _patch_abilities(self, card, components):
        before, after = self._initial.get("components_abilities", {}), self.components_abilities
        paths = {"Armor": ("ArmorAmount", "BaseValue"), "SplashDamage": ("DamageAmount",),
                 "Untrickable": ("Counters", "Counters", 0, "Value")}
        for key in dict.fromkeys([*before, *after]):
            if key in before and key in after and same_json(before[key], after[key]):
                continue
            if key in ("Aquatic", "Teamup"):
                card["is" + key] = key in after
            if key not in after:
                components.remove(key)
                if key == "Teamup":
                    components.remove("CreateInFront")
            elif key not in before:
                if key == "Teamup" and components.find("CreateInFront") is not None:
                    raise ValueError("Cannot infer the owner of an existing CreateInFront")
                components.items.extend(self._ability_components({key: after[key]}))
            elif key == "Teamup":
                if components.find("Teamup") is None:
                    raise ValueError("Cannot edit Teamup on a standalone CreateInFront")
                components.toggle("CreateInFront", after[key])
            elif key in paths:
                components.write(key, paths[key], after[key])
            else:
                raise ValueError(f"Remove {key} explicitly instead of changing a flag's value")

    def append_component(self, component):
        """Append an explicit root object. Index operations use the current generated order."""
        if not isinstance(component, dict) or not isinstance(component.get("$type"), str):
            raise ValueError("Expected a typed component")
        card = self.generate_json_dict()[str(self.guid)]
        ComponentList(card).items.append(deepcopy(component))
        self._adopt_components(card, _root_name(component["$type"]))

    def remove_component(self, index):
        card = self.generate_json_dict()[str(self.guid)]
        items = ComponentList(card).items
        if type(index) is not int or not 0 <= index < len(items):
            raise ValueError("Component index out of range")
        if _root_name(items[index].get("$type")) == "Card":
            raise ValueError("Cannot remove card identity")
        removed = items.pop(index)
        self._adopt_components(card, _root_name(removed.get("$type")))

    def _adopt_components(self, card, name):
        # Explicit raw operations target one component only, even when its type repeats.
        remaining = [c for c in ComponentList(card).items if _root_name(c.get("$type")) == name]
        if name in ("Aquatic", "Teamup", "Superpower", "PrimarySuperpower", "Environment"):
            field = {"Aquatic": "isAquatic", "Teamup": "isTeamup", "Superpower": "isPower",
                     "PrimarySuperpower": "isPrimaryPower", "Environment": "isEnv"}[name]
            if name == "Teamup" and not remaining and ComponentList(card).find("CreateInFront") is not None:
                raise ValueError("Remove linked CreateInFront before removing Teamup")
            if not remaining or len(remaining) == 1:
                card[field] = bool(remaining)
        if name in ("SunCost", "Attack", "Health") and len(remaining) <= 1:
            field = {"SunCost": "SunCostValue", "Attack": "AttackValue", "Health": "MaxHealth"}[name]
            value = safe_get(remaining[0], "$data", field, "BaseValue") if remaining else 0
            if type(value) is not int:
                raise ValueError(f"Missing {name} BaseValue")
            card["display" + name] = value
        updated = self.from_json(card, guid=self.guid)
        updated._linked = self._linked
        updated._display_base = self._display_base
        updated.sync_display_abilities()
        self.__dict__.update(vars(updated))


class ComponentList:
    """Patch one unambiguous component or reject the edit. No type-based deduplication."""

    def __init__(self, card):
        self.card = card

    @property
    def items(self):
        return self.card.setdefault("entity", {}).setdefault("components", [])

    def find(self, *names):
        matches = [c for c in self.items if _root_name(c.get("$type")) in names]
        if not matches and any(parse_type_str(c.get("$type")) in names for c in self.items):
            raise ValueError(f"Unsupported component namespace for {names}")
        if len(matches) > 1:
            raise ValueError(f"Ambiguous component {names}, select an occurrence by index")
        return matches[0] if matches else None

    def add(self, name, data=None):
        component = {"$type": build_type_str(name), "$data": data or {}}
        self.items.append(component)
        return component

    def remove(self, name):
        component = self.find(name)
        if component is not None:
            self.items.remove(component)

    def toggle(self, name, enabled):
        if not enabled:
            self.remove(name)
        elif self.find(name) is None:
            self.add(name)

    def write(self, name, path, value, defaults=None):
        component = self.find(name)
        if component is None:
            component = self.add(name, defaults)
        data = component.setdefault("$data", {})
        for key in path[:-1]:
            if isinstance(key, int):
                if not isinstance(data, list) or len(data) != 1:
                    raise ValueError(f"{name} requires exactly one counter")
                data = data[key]
            elif isinstance(data, dict):
                data = data.setdefault(key, {})
            else:
                raise ValueError(f"Unsupported {name} structure")
        if not isinstance(data, dict):
            raise ValueError(f"Unsupported {name} structure")
        data[path[-1]] = deepcopy(value)
