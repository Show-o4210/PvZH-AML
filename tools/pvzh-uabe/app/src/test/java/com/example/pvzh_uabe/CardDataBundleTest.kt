// SPDX-License-Identifier: GPL-3.0-or-later

package com.example.pvzh_uabe

import com.example.pvzh_uabe.bundle.CardDataBundle
import com.example.pvzh_uabe.bundle.UnityFs
import com.example.pvzh_uabe.bundle.UnityFsMeta
import com.example.pvzh_uabe.model.CardJson
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.nio.ByteBuffer
import java.nio.ByteOrder

class CardDataBundleTest {
    @Test
    fun growsAndShrinksCardJsonWithoutChangingAssetBundleObject() {
        val originalJson = """{"900001":{"displayAttack":3,"fixtureTag":"keep"}}"""
        val fixture = makeFixture(originalJson)
        val original = CardDataBundle.extract(fixture.bundle)
        assertEquals(originalJson, original.rawJson)

        val cardId = "900001"
        val card = original.cards.getJSONObject(cardId)
        val note = "合成测试".repeat(20)
        CardJson.applyStats(card, attack = 14, health = null, sunCost = null, rarity = null, usable = null)
        card.put("fixtureNote", note)
        val grownBundle = CardDataBundle.repack(fixture.bundle, CardDataBundle.toPrettyJson(original.cards))

        val grown = CardDataBundle.extract(grownBundle)
        assertTrue(grown.info.jsonBytesUtf8 > original.info.jsonBytesUtf8)
        assertTrue(grown.info.jsonBytesUtf8 > grown.info.jsonChars)
        val grownCard = grown.cards.getJSONObject(cardId)
        assertEquals(14, CardJson.toSummary(cardId, grownCard).attack)
        assertEquals("keep", grownCard.getString("fixtureTag"))
        assertEquals(note, grownCard.getString("fixtureNote"))
        val grownAssetOffset = assertObjectLayout(fixture, grownBundle, grown.info.jsonBytesUtf8)

        grownCard.remove("fixtureNote")
        val shrunkBundle = CardDataBundle.repack(grownBundle, grown.cards.toString())
        val shrunk = CardDataBundle.extract(shrunkBundle)
        assertTrue(shrunk.info.jsonBytesUtf8 < grown.info.jsonBytesUtf8)
        val shrunkCard = shrunk.cards.getJSONObject(cardId)
        assertEquals(14, CardJson.toSummary(cardId, shrunkCard).attack)
        assertEquals("keep", shrunkCard.getString("fixtureTag"))
        assertFalse(shrunkCard.has("fixtureNote"))
        val shrunkAssetOffset = assertObjectLayout(fixture, shrunkBundle, shrunk.info.jsonBytesUtf8)
        assertTrue(shrunkAssetOffset < grownAssetOffset)
        assertEquals(originalJson, CardDataBundle.extract(fixture.bundle).rawJson)
    }

    private fun assertObjectLayout(fixture: Fixture, bundle: ByteArray, scriptSize: Int): Long {
        val (metadata, cab) = UnityFs.parse(bundle)
        assertEquals("CAB-synthetic", metadata.nodePath)

        val header = ByteBuffer.wrap(cab).order(ByteOrder.BIG_ENDIAN)
        assertEquals(cab.size.toLong(), header.getLong(24))
        val dataOffset = header.getLong(32).toInt()
        val objectTable = ByteBuffer.wrap(cab).order(ByteOrder.LITTLE_ENDIAN)
        val textObjectSize = roundUp(12 + 4 + scriptSize, 4)
        assertEquals(0L, objectTable.getLong(fixture.textEntry + 8))
        assertEquals(textObjectSize, objectTable.getInt(fixture.textEntry + 16))

        assertEquals(1L, objectTable.getLong(fixture.assetEntry))
        val relativeAssetOffset = objectTable.getLong(fixture.assetEntry + 8)
        assertEquals(roundUp(textObjectSize, 8).toLong(), relativeAssetOffset)
        val assetSize = objectTable.getInt(fixture.assetEntry + 16)
        val assetStart = dataOffset + relativeAssetOffset.toInt()
        assertArrayEquals(otherObject, cab.copyOfRange(assetStart, assetStart + assetSize))
        return relativeAssetOffset
    }

    private fun makeFixture(script: String): Fixture {
        val textAsset = alignedString("cards") + alignedString(script)
        val relativeAssetOffset = roundUp(textAsset.size, 8)

        // A synthetic little-endian SerializedFile v22 with two entries and no type trees.
        val metadata = ByteBuffer.allocate(256).order(ByteOrder.LITTLE_ENDIAN)
        metadata.put("2022.3.0f1\u0000".encodeToByteArray()).putInt(0).put(0).putInt(2)
        metadata.putType(49)  // TextAsset
        metadata.putType(142) // AssetBundle
        metadata.putInt(2)
        metadata.position(roundUp(metadata.position(), 4))
        val headerSize = 48
        val textEntry = headerSize + metadata.position()
        metadata.putLong(-79917718294181953L).putLong(0).putInt(textAsset.size).putInt(0)
        val assetEntry = headerSize + metadata.position()
        metadata.putLong(1).putLong(relativeAssetOffset.toLong()).putInt(otherObject.size).putInt(1)
        metadata.putInt(0).putInt(0).putInt(0).put(0) // Scripts, externals, ref types, user info.

        val dataOffset = roundUp(headerSize + metadata.position(), 16)
        val cab = ByteBuffer.allocate(dataOffset + relativeAssetOffset + otherObject.size)
            .order(ByteOrder.BIG_ENDIAN)
        cab.putLong(0).putInt(22).putLong(0).putInt(metadata.position())
        cab.putLong(cab.capacity().toLong()).putLong(dataOffset.toLong()).putLong(0)
        cab.put(metadata.array(), 0, metadata.position())
        cab.position(dataOffset)
        cab.put(textAsset)
        cab.position(dataOffset + relativeAssetOffset)
        cab.put(otherObject)

        val node = UnityFsMeta(7, "5.x.x", "2022.3.0f1", 0, ByteArray(16), "CAB-synthetic", 4)
        return Fixture(UnityFs.build(node, cab.array()), textEntry, assetEntry)
    }

    private fun ByteBuffer.putType(classId: Int) {
        putInt(classId).put(0).putShort(-1).put(ByteArray(16))
    }

    private fun alignedString(value: String): ByteArray {
        val bytes = value.encodeToByteArray()
        return ByteBuffer.allocate(roundUp(4 + bytes.size, 4))
            .order(ByteOrder.LITTLE_ENDIAN)
            .putInt(bytes.size)
            .put(bytes)
            .array()
    }

    private fun roundUp(value: Int, alignment: Int): Int = (value + alignment - 1) / alignment * alignment

    private data class Fixture(val bundle: ByteArray, val textEntry: Int, val assetEntry: Int)

    private val otherObject = byteArrayOf(0x45, 0, 0x7F, 0xA5.toByte(), 0x4C, 0, 0x23, 0x42)
}
