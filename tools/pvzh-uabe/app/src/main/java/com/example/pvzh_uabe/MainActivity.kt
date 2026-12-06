// SPDX-License-Identifier: GPL-3.0-or-later

package com.example.pvzh_uabe

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import com.example.pvzh_uabe.ui.AppViewModel
import com.example.pvzh_uabe.ui.MainScreen
import com.example.pvzh_uabe.ui.theme.PVZHUABETheme

class MainActivity : ComponentActivity() {
    private val viewModel: AppViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            PVZHUABETheme {
                MainScreen(viewModel)
            }
        }
    }
}
