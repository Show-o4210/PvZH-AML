// SPDX-License-Identifier: GPL-3.0-or-later

package com.example.pvzh_uabe.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val DarkColors = darkColorScheme(
    primary = Color(0xFF8CDB83),
    secondary = Color(0xFFB5E9D1),
    tertiary = Color(0xFFFFD66B),
    background = Color(0xFF101711),
    surface = Color(0xFF172019),
    surfaceVariant = Color(0xFF243027),
    onPrimary = Color(0xFF073915),
    onBackground = Color(0xFFE1EBDD),
    onSurface = Color(0xFFE1EBDD),
)

private val LightColors = lightColorScheme(
    primary = Color(0xFF286A3B),
    secondary = Color(0xFF42664A),
    tertiary = Color(0xFF8A5A00),
    background = Color(0xFFF6F8F1),
    surface = Color(0xFFFCFEF8),
    surfaceVariant = Color(0xFFE8EEE4),
    onPrimary = Color.White,
    onBackground = Color(0xFF182019),
    onSurface = Color(0xFF182019),
)

@Composable
fun PVZHUABETheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = if (isSystemInDarkTheme()) DarkColors else LightColors,
        content = content,
    )
}
