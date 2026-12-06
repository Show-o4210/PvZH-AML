// SPDX-License-Identifier: GPL-3.0-or-later

package com.example.pvzh_uabe.ui

import android.app.Application
import android.net.Uri
import android.provider.OpenableColumns
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.example.pvzh_uabe.bundle.CardDataBundle
import com.example.pvzh_uabe.model.CardJson
import com.example.pvzh_uabe.model.CardSummary
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

data class UiState(
    val busy: Boolean = false,
    val status: String? = null,
    val error: String? = null,
    val bundleInfo: CardDataBundle.BundleInfo? = null,
    val jsonName: String? = null,
    val jsonUtf8Bytes: Int? = null,
    val summaries: List<CardSummary> = emptyList(),
    val query: String = "",
) {
    val hasCards: Boolean
        get() = jsonUtf8Bytes != null
}

class AppViewModel(app: Application) : AndroidViewModel(app) {
    private val resolver = app.contentResolver
    private val mutableState = MutableStateFlow(UiState())
    val state = mutableState.asStateFlow()

    private var originalBundle: ByteArray? = null
    private var cardsRoot: JSONObject? = null

    fun setQuery(query: String) {
        mutableState.update { it.copy(query = query) }
    }

    fun importBundle(uri: Uri) = runFileOperation {
        val (source, extracted, summaries) = withContext(Dispatchers.IO) {
            val name = displayName(uri, "card_data")
            val bytes = readDocument(uri)
            val result = CardDataBundle.extract(bytes, name)
            Triple(bytes, result, CardJson.summarize(result.cards))
        }
        originalBundle = source
        cardsRoot = extracted.cards
        mutableState.update {
            it.copy(
                bundleInfo = extracted.info,
                jsonName = null,
                jsonUtf8Bytes = extracted.info.jsonBytesUtf8,
                summaries = summaries,
                status = "已载入 ${extracted.info.displayName}",
            )
        }
    }

    fun exportJson(uri: Uri) = runFileOperation {
        val cards = checkNotNull(cardsRoot) { "请先载入 Bundle 或 JSON" }
        val size = withContext(Dispatchers.IO) {
            val bytes = CardDataBundle.toPrettyJson(cards).encodeToByteArray()
            writeDocument(uri, bytes)
            bytes.size
        }
        mutableState.update { it.copy(status = "已导出 JSON（$size 字节）") }
    }

    fun importJson(uri: Uri) = runFileOperation {
        val (name, cards, summary) = withContext(Dispatchers.IO) {
            val bytes = readDocument(uri)
            val parsed = CardDataBundle.parseCardsJson(bytes.decodeToString())
            require(parsed.length() > 0) { "JSON 根对象为空" }
            Triple(displayName(uri, "cards.json"), parsed, CardJson.summarize(parsed) to bytes.size)
        }
        val (summaries, byteSize) = summary
        cardsRoot = cards
        mutableState.update {
            it.copy(
                jsonName = name,
                jsonUtf8Bytes = byteSize,
                summaries = summaries,
                status = "已载入 JSON「$name」",
            )
        }
    }

    fun exportBundle(uri: Uri) = runFileOperation {
        val original = checkNotNull(originalBundle) { "请先载入原始 Bundle" }
        val cards = checkNotNull(cardsRoot) { "没有可写回的 JSON" }
        val size = withContext(Dispatchers.IO) {
            val bytes = CardDataBundle.repack(original, cards.toString(), compact = true)
            writeDocument(uri, bytes)
            bytes.size
        }
        mutableState.update { it.copy(status = "已导出新 Bundle（$size 字节）") }
    }

    fun suggestedJsonName(): String {
        val base = state.value.bundleInfo?.displayName?.substringBeforeLast('.') ?: return "cards.json"
        return "${base}_cards.json"
    }

    fun suggestedBundleName(): String = "modded_${state.value.bundleInfo?.displayName ?: "card_data"}"

    private fun runFileOperation(operation: suspend () -> Unit) {
        if (state.value.busy) return
        mutableState.update { it.copy(busy = true, status = null, error = null) }
        viewModelScope.launch {
            try {
                operation()
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                mutableState.update { it.copy(error = error.message ?: "处理文件时发生错误") }
            } finally {
                mutableState.update { it.copy(busy = false) }
            }
        }
    }

    private fun readDocument(uri: Uri): ByteArray =
        resolver.openInputStream(uri)?.use { it.readBytes() } ?: error("无法读取所选文件")

    private fun writeDocument(uri: Uri, bytes: ByteArray) {
        resolver.openOutputStream(uri, "wt")?.use { it.write(bytes) } ?: error("无法写入所选文件")
    }

    private fun displayName(uri: Uri, fallback: String): String =
        resolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { cursor ->
            if (cursor.moveToFirst()) cursor.getString(0) else null
        } ?: uri.lastPathSegment ?: fallback
}
