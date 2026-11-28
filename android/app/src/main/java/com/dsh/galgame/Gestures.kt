package com.dsh.galgame

import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.input.pointer.PointerInputChange
import androidx.compose.ui.input.pointer.PointerInputScope
import kotlinx.coroutines.withTimeoutOrNull

suspend fun PointerInputScope.detectGalgameGestures(
    longPressMs: Long = 500L,
    touchSlop: Float = 24f,
    onTap: () -> Unit,
    onLongPress: () -> Unit,
    onSwipeLeft: () -> Unit,
    onSwipeRight: () -> Unit,
    onSwipeVertical: (up: Boolean) -> Unit,
) {
    awaitEachGesture {
        val down = awaitFirstDown(requireUnconsumed = false)
        val start = down.position
        val startedAt = System.currentTimeMillis()
        var moved = false
        var longFired = false
        var up: PointerInputChange? = null

        while (true) {
            val remaining = longPressMs - (System.currentTimeMillis() - startedAt)
            val event = if (!moved && !longFired && remaining > 0L) {
                withTimeoutOrNull(remaining) { awaitPointerEvent() }
            } else {
                awaitPointerEvent()
            }
            if (event == null) {
                longFired = true
                down.consume()
                onLongPress()
                while (true) {
                    val e = awaitPointerEvent()
                    val c = e.changes.firstOrNull { it.id == down.id } ?: break
                    if (!c.pressed) {
                        up = c
                        break
                    }
                    c.consume()
                }
                break
            }
            val change = event.changes.firstOrNull { it.id == down.id } ?: break
            if (!change.pressed) {
                up = change
                break
            }
            if ((change.position - start).getDistance() > touchSlop) moved = true
        }

        if (longFired) return@awaitEachGesture
        val end = up ?: return@awaitEachGesture
        val dx = end.position.x - start.x
        val dy = end.position.y - start.y
        val adx = if (dx < 0f) -dx else dx
        val ady = if (dy < 0f) -dy else dy
        when {
            adx < touchSlop && ady < touchSlop -> onTap()
            adx > ady -> if (dx < 0f) onSwipeLeft() else onSwipeRight()
            else -> onSwipeVertical(dy < 0f)
        }
    }
}

fun Offset.distanceTo(other: Offset): Float = (this - other).getDistance()
