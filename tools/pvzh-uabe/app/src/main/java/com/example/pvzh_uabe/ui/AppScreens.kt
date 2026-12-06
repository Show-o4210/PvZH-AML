// SPDX-License-Identifier: GPL-3.0-or-later

package com.example.pvzh_uabe.ui

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.example.pvzh_uabe.model.CardJson
import com.example.pvzh_uabe.model.CardSummary

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MainScreen(viewModel: AppViewModel) {
    val state by viewModel.state.collectAsState()
    var showCredits by rememberSaveable { mutableStateOf(false) }
    val filtered = remember(state.summaries, state.query) {
        CardJson.filter(state.summaries, state.query)
    }

    val openBundle = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) {
        it?.let(viewModel::importBundle)
    }
    val saveJson = rememberLauncherForActivityResult(
        ActivityResultContracts.CreateDocument("application/json"),
    ) {
        it?.let(viewModel::exportJson)
    }
    val openJson = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) {
        it?.let(viewModel::importJson)
    }
    val saveBundle = rememberLauncherForActivityResult(
        ActivityResultContracts.CreateDocument("application/octet-stream"),
    ) {
        it?.let(viewModel::exportBundle)
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("PVZH 卡牌工坊") },
                actions = { TextButton(onClick = { showCredits = true }) { Text("致谢") } },
            )
        },
    ) { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            if (state.busy) {
                item { LinearProgressIndicator(Modifier.fillMaxWidth()) }
            }
            (state.error ?: state.status)?.let { message ->
                item {
                    Text(
                        text = message,
                        color = if (state.error != null) MaterialTheme.colorScheme.error
                        else MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }
            }
            item {
                val info = state.bundleInfo
                WorkflowCard(
                    title = "载入原始 Bundle",
                    description = info?.let { "${it.displayName} · Unity ${it.engine}" }
                        ?: "从普通文件夹选择 card_data_* 文件。",
                ) {
                    Button(
                        onClick = { openBundle.launch(arrayOf("*/*")) },
                        enabled = !state.busy,
                    ) { Text(if (info == null) "选择 Bundle" else "重新选择 Bundle") }
                }
            }
            item {
                WorkflowCard(
                    title = "导出 cards JSON",
                    description = "导出后可用文本编辑器修改卡牌数据。",
                ) {
                    OutlinedButton(
                        onClick = { saveJson.launch(viewModel.suggestedJsonName()) },
                        enabled = state.hasCards && !state.busy,
                    ) { Text("导出 JSON") }
                }
            }
            item {
                WorkflowCard(
                    title = "载入修改后的 JSON",
                    description = state.jsonName?.let { "$it · ${state.jsonUtf8Bytes} 字节" }
                        ?: "载入后可以搜索与预览卡牌。",
                ) {
                    OutlinedButton(
                        onClick = { openJson.launch(arrayOf("*/*")) },
                        enabled = !state.busy,
                    ) { Text("选择 JSON") }
                }
            }
            item {
                WorkflowCard(
                    title = "重新打包",
                    description = "将当前 JSON 写入新 Bundle。",
                ) {
                    Button(
                        onClick = { saveBundle.launch(viewModel.suggestedBundleName()) },
                        enabled = state.hasCards && state.bundleInfo != null && !state.busy,
                    ) { Text("导出新 Bundle") }
                }
            }
            if (state.summaries.isNotEmpty()) {
                item {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text("卡牌预览", style = MaterialTheme.typography.titleMedium)
                        Text("${filtered.size} / ${state.summaries.size}")
                    }
                }
                item {
                    OutlinedTextField(
                        value = state.query,
                        onValueChange = viewModel::setQuery,
                        modifier = Modifier.fillMaxWidth(),
                        singleLine = true,
                        label = { Text("搜索卡牌 ID、阵营或系列") },
                    )
                }
                items(filtered, key = { it.id }) { card -> PreviewCardRow(card) }
            }
        }
    }

    if (showCredits) {
        AlertDialog(
            onDismissRequest = { showCredits = false },
            title = { Text("原项目贡献者") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("北海提出移动端工具方向，并协助优化文案。")
                    Text("鱼为原版绘制应用图标，并参与测试。")
                }
            },
            confirmButton = { TextButton(onClick = { showCredits = false }) { Text("关闭") } },
        )
    }
}

@Composable
private fun WorkflowCard(
    title: String,
    description: String,
    action: @Composable () -> Unit,
) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
            Text(
                description,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.bodyMedium,
            )
            action()
        }
    }
}

@Composable
private fun PreviewCardRow(card: CardSummary) {
    Card(Modifier.fillMaxWidth()) {
        Row(
            Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Column(Modifier.weight(1f)) {
                Text(
                    card.title,
                    fontWeight = FontWeight.SemiBold,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Text(
                    card.id,
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
            Text(
                "${card.sunCost} ☀  ${card.attack} ⚔  ${card.health} ♥",
                style = MaterialTheme.typography.labelMedium,
                color = MaterialTheme.colorScheme.primary,
                fontWeight = FontWeight.Bold,
            )
        }
    }
}
