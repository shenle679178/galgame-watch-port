package com.dsh.galgame

import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun CgScreen(
    pack: ResourcePack,
    images: ImageStore,
    index: Int,
    onIndex: (Int) -> Unit,
    onExit: () -> Unit,
) {
    val list = pack.cgList
    if (list.isEmpty()) {
        Box(Modifier.fillMaxSize().background(Color.Black), contentAlignment = Alignment.Center) {
            Text("资源包里没有 CG", color = Color.White, fontSize = 14.sp)
        }
        return
    }
    val safeIndex = index.coerceIn(0, list.lastIndex)
    val cg = list[safeIndex]
    var showUi by remember { mutableStateOf(true) }
    var scale by remember { mutableFloatStateOf(1f) }
    var offset by remember { mutableStateOf(Offset.Zero) }

    Box(Modifier.fillMaxSize().background(Color.Black)) {
        AssetImage(
            path = cg.image,
            store = images,
            modifier = Modifier
                .fillMaxSize()
                .graphicsLayer(
                    scaleX = scale,
                    scaleY = scale,
                    translationX = offset.x,
                    translationY = offset.y,
                ),
            contentScale = ContentScale.Fit,
        )

        Box(
            Modifier
                .fillMaxSize()
                .pointerInput(Unit) {
                    detectTransformGestures { _, pan, zoom, _ ->
                        val next = (scale * zoom).coerceIn(1f, 4f)
                        scale = next
                        offset = if (next > 1.01f) offset + pan else Offset.Zero
                    }
                }
                .pointerInput(scale) {
                    if (scale <= 1.01f) {
                        var total = 0f
                        detectHorizontalDragGestures(
                            onDragEnd = {
                                if (total < -80f) onExit()
                                total = 0f
                            },
                            onHorizontalDrag = { change, drag ->
                                total += drag
                                change.consume()
                            },
                        )
                    }
                }
                .pointerInput(showUi) {
                    if (!showUi) {
                        detectTapGestures { showUi = true }
                    }
                },
        )

        if (showUi) {
            Text(
                "${safeIndex + 1}/${list.size} · ${cg.title}",
                color = Color.White,
                fontSize = 11.sp,
                modifier = Modifier
                    .align(Alignment.TopCenter)
                    .padding(top = 14.dp),
            )

            TextButton(
                onClick = { onIndex((safeIndex - 1 + list.size) % list.size) },
                modifier = Modifier
                    .align(Alignment.CenterStart)
                    .padding(start = 24.dp)
                    .size(width = 48.dp, height = 48.dp),
            ) { Text("‹", fontSize = 30.sp, color = Color.White) }

            TextButton(
                onClick = { onIndex((safeIndex + 1) % list.size) },
                modifier = Modifier
                    .align(Alignment.CenterEnd)
                    .padding(end = 24.dp)
                    .size(width = 48.dp, height = 48.dp),
            ) { Text("›", fontSize = 30.sp, color = Color.White) }

            Surface(
                color = Color.Black.copy(alpha = 0.55f),
                shape = RoundedCornerShape(12.dp),
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .padding(bottom = 14.dp),
            ) {
                TextButton(onClick = { showUi = false }) {
                    Text("清屏", color = Color.White, fontSize = 12.sp)
                }
            }
        }
    }
}
