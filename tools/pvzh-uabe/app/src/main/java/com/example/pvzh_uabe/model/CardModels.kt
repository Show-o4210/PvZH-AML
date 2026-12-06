// SPDX-License-Identifier: GPL-3.0-or-later
// Archived from the July 2026 PVZHUABE Android prototype.

package com.example.pvzh_uabe.model

import org.json.JSONObject

data class CardSummary(
    val id: String,
    val faction: String,
    val setName: String,
    val rarity: Int,
    val attack: Int,
    val health: Int,
    val sunCost: Int,
    val isFighter: Boolean,
    val isPower: Boolean,
    val usable: Boolean,
    val prefabName: String,
) {
    val title: String
        get() = buildString {
            append("#")
            append(id)
            if (faction.isNotBlank()) {
                append(" · ")
                append(faction)
            }
            if (setName.isNotBlank()) {
                append(" · ")
                append(setName)
            }
        }
}

object CardJson {
    fun summarize(root: JSONObject): List<CardSummary> {
        val keys = root.keys().asSequence().toList().sortedWith { a, b ->
            val ai = a.toIntOrNull()
            val bi = b.toIntOrNull()
            when {
                ai != null && bi != null -> ai.compareTo(bi)
                ai != null -> -1
                bi != null -> 1
                else -> a.compareTo(b)
            }
        }
        return keys.map { id -> toSummary(id, root.getJSONObject(id)) }
    }

    fun toSummary(id: String, card: JSONObject): CardSummary {
        val attack = firstComponentBase(card, "Attack", "AttackValue")
            ?: card.optInt("displayAttack", 0)
        val health = firstComponentBase(card, "Health", "MaxHealth")
            ?: card.optInt("displayHealth", 0)
        val sun = firstComponentBase(card, "SunCost", "SunCostValue")
            ?: card.optInt("displaySunCost", 0)
        return CardSummary(
            id = id,
            faction = card.optString("faction", ""),
            setName = card.optString("set", ""),
            rarity = card.optInt("rarity", 0),
            attack = attack,
            health = health,
            sunCost = sun,
            isFighter = card.optBoolean("isFighter", false),
            isPower = card.optBoolean("isPower", false),
            usable = card.optBoolean("usable", true),
            prefabName = card.optString("prefabName", ""),
        )
    }

    fun applyStats(
        card: JSONObject,
        attack: Int?,
        health: Int?,
        sunCost: Int?,
        rarity: Int?,
        usable: Boolean?,
        syncDisplay: Boolean = true,
    ) {
        if (attack != null) {
            setComponentBase(card, "Attack", "AttackValue", attack)
            if (syncDisplay) card.put("displayAttack", attack)
        }
        if (health != null) {
            setComponentBase(card, "Health", "MaxHealth", health)
            if (syncDisplay) card.put("displayHealth", health)
        }
        if (sunCost != null) {
            setComponentBase(card, "SunCost", "SunCostValue", sunCost)
            if (syncDisplay) card.put("displaySunCost", sunCost)
        }
        if (rarity != null) {
            card.put("rarity", rarity)
        }
        if (usable != null) {
            card.put("usable", usable)
        }
    }

    private fun firstComponentBase(card: JSONObject, typeName: String, valueKey: String): Int? {
        val components = card.optJSONObject("entity")?.optJSONArray("components") ?: return null
        for (i in 0 until components.length()) {
            val comp = components.optJSONObject(i) ?: continue
            val type = comp.optString("\$type", "")
            if (!type.contains(typeName)) continue
            val data = comp.optJSONObject("\$data") ?: continue
            val nested = data.optJSONObject(valueKey) ?: continue
            if (nested.has("BaseValue")) return nested.optInt("BaseValue")
        }
        return null
    }

    private fun setComponentBase(card: JSONObject, typeName: String, valueKey: String, value: Int) {
        val entity = card.optJSONObject("entity") ?: return
        val components = entity.optJSONArray("components") ?: return
        for (i in 0 until components.length()) {
            val comp = components.optJSONObject(i) ?: continue
            val type = comp.optString("\$type", "")
            if (!type.contains(typeName)) continue
            val data = comp.optJSONObject("\$data") ?: JSONObject().also { comp.put("\$data", it) }
            val nested = data.optJSONObject(valueKey) ?: JSONObject().also { data.put(valueKey, it) }
            nested.put("BaseValue", value)
            return
        }
    }

    fun filter(list: List<CardSummary>, query: String): List<CardSummary> {
        val q = query.trim()
        if (q.isEmpty()) return list
        val lower = q.lowercase()
        return list.filter {
            it.id.contains(lower, ignoreCase = true) ||
                it.faction.contains(lower, ignoreCase = true) ||
                it.setName.contains(lower, ignoreCase = true) ||
                it.prefabName.contains(lower, ignoreCase = true) ||
                it.title.lowercase().contains(lower)
        }
    }
}
