package com.dsh.galgame

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun SaveScreen(
    pack: ResourcePack,
    images: ImageStore,
    saves: SaveStore,
    mode: String,
    game: GameState?,
    onSave: (Int) -> Unit,
    onLoad: (SaveSlot) -> Unit,
    onBack: () -> Unit,
    onToast: (String) -> Unit,
) {
    val count = pack.saveConfig.slots
    var slots by remember(mode) { mutableStateOf(saves.loadAll(count)) }
    val title = if (mode == "save") "存档" else "读档"
    val fields = pack.saveConfig.fields.filter { it.enabled }
    val showThumb = pack.saveConfig.thumbnail || fields.any { it.key == "thumbnail" }

    ScreenFrame(title, onBack) { modifier ->
        LazyColumn(
            modifier = modifier,
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            items(slots, key = { it.index }) { slot ->
                Surface(
                    color = MaterialTheme.colorScheme.surface,
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.fillMaxWidth().heightIn(min = 68.dp),
                ) {
                    Row(
                        Modifier.padding(8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        if (showThumb) {
                            AssetImage(
                                path = slot.thumbnail,
                                store = images,
                                modifier = Modifier.width(50.dp).height(64.dp),
                                contentScale = ContentScale.Crop,
                            )
                        }
                        Spacer(Modifier.width(8.dp))
                        Column(Modifier.weight(1f)) {
                            Text(
                                "槽 ${slot.index + 1}",
                                color = MaterialTheme.colorScheme.onSurface,
                                fontSize = 12.sp,
                                fontWeight = FontWeight.SemiBold,
                            )
                            if (fields.isEmpty()) {
                                Text(
                                    SaveStore.formatTime(slot.time),
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    fontSize = 10.sp,
                                )
                                Text(
                                    slot.nodeTitle.ifBlank { "空槽位" },
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    fontSize = 10.sp,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis,
                                )
                            } else {
                                fields.forEach { field ->
                                    val value = when (field.key) {
                                        "time" -> SaveStore.formatTime(slot.time)
                                        "nodeTitle" -> slot.nodeTitle.ifBlank { "空槽位" }
                                        "thumbnail" -> ""
                                        else -> ""
                                    }
                                    if (field.key != "thumbnail") {
                                        Text(
                                            "${field.label} $value",
                                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                                            fontSize = 9.sp,
                                            maxLines = 1,
                                            overflow = TextOverflow.Ellipsis,
                                        )
                                    }
                                }
                            }
                        }
                        Column(Modifier.width(74.dp)) {
                            if (mode == "save") {
                                AppButton(
                                    label = "保存",
                                    onClick = {
                                        onSave(slot.index)
                                        slots = saves.loadAll(count)
                                    },
                                    enabled = game != null,
                                )
                            } else {
                                AppButton(
                                    label = "读取",
                                    onClick = {
                                        if (slot.exists) onLoad(slot) else onToast("槽位为空")
                                    },
                                    enabled = slot.exists,
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
