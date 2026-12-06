// SPDX-License-Identifier: GPL-3.0-or-later
// Archived from the July 2026 PVZHUABE Android prototype.

package com.example.pvzh_uabe.bundle

import org.json.JSONObject
import java.io.File
import java.nio.charset.StandardCharsets

/**
 * Specialized reader/writer for PVZH `card_data_*` AssetBundles.
 *
 * Layout: UnityFS → one CAB → TextAsset "cards" (JSON string, any length) + AssetBundle.
 * Replace path always re-serializes the TextAsset, so JSON can grow or shrink freely
 * (not a fixed-size hex patch).
 */
object CardDataBundle {
    private const val TEXT_PATH_ID = -79917718294181953L
    private const val AB_PATH_ID = 1L
    private val TEXT_MARKER =
        byteArrayOf(0x05, 0x00, 0x00, 0x00) + "cards".toByteArray(StandardCharsets.UTF_8)

    data class BundleInfo(
        val displayName: String,
        val cardCount: Int,
        val engine: String,
        val bundleBytes: Long,
        val jsonChars: Int,
        val jsonBytesUtf8: Int,
    )

    data class ExtractResult(
        val meta: UnityFsMeta,
        val rawJson: String,
        val cards: JSONObject,
        val info: BundleInfo,
    )

    /** Parse bundle bytes → cards JSON (auto-fixes a common missing-comma dump issue). */
    fun extract(bundleBytes: ByteArray, displayName: String = "bundle"): ExtractResult {
        val (meta, cab) = UnityFs.parse(bundleBytes)
        val rawJson = extractScript(cab).first
        val cards = parseCardsJson(rawJson)
        val utf8Len = rawJson.toByteArray(StandardCharsets.UTF_8).size
        val info = BundleInfo(
            displayName = displayName,
            cardCount = cards.length(),
            engine = meta.engine,
            bundleBytes = bundleBytes.size.toLong(),
            jsonChars = rawJson.length,
            jsonBytesUtf8 = utf8Len,
        )
        return ExtractResult(meta, rawJson, cards, info)
    }

    /**
     * Rebuild a new AssetBundle from an original bundle + full cards JSON text.
     * [jsonText] may be pretty or compact; length may differ from the original.
     */
    fun repack(originalBundle: ByteArray, jsonText: String, compact: Boolean = true): ByteArray {
        // Validate & normalize JSON so we never write broken script into the bundle.
        val cards = parseCardsJson(jsonText)
        val script = if (compact) {
            // Compact single-line: smaller bundle, stable for game loaders.
            cards.toString()
        } else {
            cards.toString(4)
        }
        val (meta, cab) = UnityFs.parse(originalBundle)
        val newCab = replaceScript(cab, script)
        return UnityFs.build(meta, newCab)
    }

    /** Pretty-print cards JSON for human editing. */
    fun toPrettyJson(cards: JSONObject): String = cards.toString(4)

    fun parseCardsJson(script: String): JSONObject {
        return try {
            JSONObject(script)
        } catch (_: Exception) {
            val fixed = script.replace(Regex("""\}\s*\{"""), "},{")
            JSONObject(fixed)
        }
    }

    // --- File helpers (tests / desktop-like paths) ---

    fun readCards(file: File): JSONObject = extract(file.readBytes(), file.name).cards

    fun writeCards(input: File, cards: JSONObject, output: File, compact: Boolean = true) {
        val out = repack(input.readBytes(), cards.toString(), compact)
        output.parentFile?.mkdirs()
        output.writeBytes(out)
    }

    fun inspect(file: File): BundleInfo = extract(file.readBytes(), file.name).info

    // --- Binary TextAsset replace (variable length) ---

    private data class ScriptInfo(
        val table: Int,
        val byteStartRel: Long,
        val byteSize: Int,
        val dataOffset: Int,
        val absStart: Int,
        val name: ByteArray,
        val abRel: Long,
    )

    private fun extractScript(cab: ByteArray): Pair<String, ScriptInfo> {
        val marker = indexOf(cab, TEXT_MARKER)
        require(marker >= 0) { "TextAsset marker not found（不是 card_data 类 bundle？）" }
        val dataOffset = marker
        val table = indexOf(cab, longToLeBytes(TEXT_PATH_ID))
        require(table >= 0) { "TextAsset path_id not found" }
        val byteStartRel = getLongLe(cab, table + 8)
        val byteSize = getIntLe(cab, table + 16)
        val absStart = dataOffset + byteStartRel.toInt()
        val obj = cab.copyOfRange(absStart, absStart + byteSize)
        val (name, off) = readAlignedString(obj, 0)
        val (scriptBytes, _) = readAlignedString(obj, off)
        val abTable = indexOf(cab, longToLeBytes(AB_PATH_ID), table)
        require(abTable >= 0) { "AssetBundle path_id not found" }
        val abRel = getLongLe(cab, abTable + 8)
        val info = ScriptInfo(table, byteStartRel, byteSize, dataOffset, absStart, name, abRel)
        return String(scriptBytes, StandardCharsets.UTF_8) to info
    }

    /**
     * Replace TextAsset.m_Script with [newScript] of any length.
     * Updates object sizes / offsets and SerializedFile file_size — not a fixed buffer patch.
     */
    private fun replaceScript(cab: ByteArray, newScript: String): ByteArray {
        val (_, info) = extractScript(cab)
        val newObj = writeAlignedString(info.name) +
            writeAlignedString(newScript.toByteArray(StandardCharsets.UTF_8))
        val newSize = newObj.size
        val pad = align(newSize, 8) - newSize
        val abNewRel = (newSize + pad).toLong()

        val rest = cab.copyOfRange(info.dataOffset + info.abRel.toInt(), cab.size)
        val out = ByteArray(info.dataOffset + newSize + pad + rest.size)
        System.arraycopy(cab, 0, out, 0, info.dataOffset)
        System.arraycopy(newObj, 0, out, info.dataOffset, newSize)
        System.arraycopy(rest, 0, out, info.dataOffset + newSize + pad, rest.size)

        putLongLe(out, info.table + 8, 0L)
        putIntLe(out, info.table + 16, newSize)

        val abTable = indexOf(out, longToLeBytes(AB_PATH_ID), info.table)
        require(abTable >= 0) { "AssetBundle path_id missing after rewrite" }
        putLongLe(out, abTable + 8, abNewRel)

        // SerializedFile v22: file_size big-endian int64 @ offset 24
        putLongBe(out, 24, out.size.toLong())
        return out
    }

    private fun putLongBe(buf: ByteArray, offset: Int, v: Long) {
        buf[offset] = ((v ushr 56) and 0xff).toByte()
        buf[offset + 1] = ((v ushr 48) and 0xff).toByte()
        buf[offset + 2] = ((v ushr 40) and 0xff).toByte()
        buf[offset + 3] = ((v ushr 32) and 0xff).toByte()
        buf[offset + 4] = ((v ushr 24) and 0xff).toByte()
        buf[offset + 5] = ((v ushr 16) and 0xff).toByte()
        buf[offset + 6] = ((v ushr 8) and 0xff).toByte()
        buf[offset + 7] = (v and 0xff).toByte()
    }
}
