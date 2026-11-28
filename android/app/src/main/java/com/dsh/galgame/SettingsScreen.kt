package com.dsh.galgame

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.roundToInt

@Composable
fun SettingsScreen(
    settings: GameSettings,
    onChange: (GameSettings) -> Unit,
    onBack: () -> Unit,
) {
    val unreadPalette = listOf("#ffffff", "#a0d2ff", "#cccccc", "#e6a0ff")
    val readPalette = listOf("#d495d4", "#e6a0ff", "#6688cc", "#aaaaaa", "#ffffff")

    ScreenFrame("设置", onBack) { modifier ->
        Column(
            modifier = modifier.padding(horizontal = 22.dp).verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            Text("文本播放速度", color = MaterialTheme.colorScheme.onSurface, fontSize = 13.sp, fontWeight = FontWeight.Bold)
            Slider(
                value = settings.textSpeed.toFloat(),
                onValueChange = { onChange(settings.copy(textSpeed = it.roundToInt().coerceIn(5, 40))) },
                valueRange = 5f..40f,
                steps = 6,
            )
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text("快", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                Text("当前 ${settings.textSpeed}ms/字", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                Text("慢", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
            }

            Text("字体大小", color = MaterialTheme.colorScheme.onSurface, fontSize = 13.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(top = 6.dp))
            Slider(
                value = settings.fontSize.toFloat(),
                onValueChange = { onChange(settings.copy(fontSize = it.roundToInt().coerceIn(16, 40))) },
                valueRange = 16f..40f,
                steps = 11,
            )
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text("小", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                Text("当前 ${settings.fontSize}px", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                Text("大", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
            }

            Text("自动播放速度", color = MaterialTheme.colorScheme.onSurface, fontSize = 13.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(top = 6.dp))
            Slider(
                value = settings.autoPlayDelay.toFloat(),
                onValueChange = { onChange(settings.copy(autoPlayDelay = it.roundToInt().coerceIn(500, 3000))) },
                valueRange = 500f..3000f,
                steps = 24,
            )
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text("快", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                Text("当前 ${settings.autoPlayDelay}ms", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                Text("慢", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
            }

            Text("屏幕亮度", color = MaterialTheme.colorScheme.onSurface, fontSize = 13.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(top = 6.dp))
            Slider(
                value = settings.screenBrightness.toFloat(),
                onValueChange = { onChange(settings.copy(screenBrightness = it.roundToInt().coerceIn(10, 100))) },
                valueRange = 10f..100f,
                steps = 8,
            )
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text("省电", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                Text("当前 ${settings.screenBrightness}%", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                Text("亮", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
            }

            Text("画面暗化（OLED 省电）", color = MaterialTheme.colorScheme.onSurface, fontSize = 13.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(top = 6.dp))
            Slider(
                value = settings.dimLevel.toFloat(),
                onValueChange = { onChange(settings.copy(dimLevel = it.roundToInt().coerceIn(0, 60))) },
                valueRange = 0f..60f,
                steps = 5,
            )
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text("原色", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                Text("当前 ${settings.dimLevel}%", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                Text("更暗", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
            }

            SwitchRow("屏幕常亮", settings.screenAlwaysOn) { onChange(settings.copy(screenAlwaysOn = it)) }
            SwitchRow("粗体", settings.boldText) { onChange(settings.copy(boldText = it)) }
            SwitchRow("仅跳过已读文本", settings.skipOnlyRead) { onChange(settings.copy(skipOnlyRead = it)) }

            Text("未读文本颜色", color = MaterialTheme.colorScheme.onSurface, fontSize = 13.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(top = 6.dp))
            ColorRow(unreadPalette, settings.unreadColor) { onChange(settings.copy(unreadColor = it)) }
            Text("已读文本颜色", color = MaterialTheme.colorScheme.onSurface, fontSize = 13.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(top = 6.dp))
            ColorRow(readPalette, settings.readColor) { onChange(settings.copy(readColor = it)) }

            Box(
                Modifier.fillMaxWidth().padding(top = 10.dp).background(
                    MaterialTheme.colorScheme.surface.copy(alpha = 0.7f),
                    androidx.compose.foundation.shape.RoundedCornerShape(10.dp),
                ).padding(10.dp),
            ) {
                Text(
                    "未读文本颜色预览 / 已读文本颜色预览",
                    color = colorOf(if (settings.readColor == "#ffffff") settings.unreadColor else settings.readColor, Color.White),
                    fontSize = (settings.fontSize * 0.68f).coerceIn(11f, 20f).sp,
                    fontWeight = if (settings.boldText) FontWeight.Bold else FontWeight.Normal,
                )
            }
            Spacer(Modifier.height(8.dp))
        }
    }
}

@Composable
private fun SwitchRow(label: String, checked: Boolean, onChecked: (Boolean) -> Unit) {
    Row(
        Modifier.fillMaxWidth().padding(top = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        Text(label, color = MaterialTheme.colorScheme.onSurface, fontSize = 13.sp)
        Switch(checked = checked, onCheckedChange = onChecked)
    }
}

@Composable
private fun ColorRow(colors: List<String>, selected: String, onSelect: (String) -> Unit) {
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.padding(vertical = 4.dp)) {
        colors.forEach { hex ->
            val c = colorOf(hex, Color.White)
            Box(
                Modifier.size(24.dp)
                    .background(c, CircleShape)
                    .clickable { onSelect(hex) },
                contentAlignment = Alignment.Center,
            ) {
                if (hex == selected) {
                    Text("✓", color = if (c == Color.White) Color.Black else Color.White, fontSize = 12.sp)
                }
            }
        }
    }
}
