package com.dsh.galgame

import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.Constraints

fun paginateText(
    text: String,
    style: TextStyle,
    measurer: TextMeasurer,
    maxWidth: Int,
    maxHeight: Int,
): List<String> {
    if (text.isEmpty()) return listOf("")
    if (maxWidth <= 0 || maxHeight <= 0) return listOf(text)
    val pages = mutableListOf<String>()
    var start = 0
    while (start < text.length) {
        var lo = start + 1
        var hi = text.length
        var best = start + 1
        while (lo <= hi) {
            val mid = (lo + hi) / 2
            val candidate = text.substring(start, mid)
            val layout = measurer.measure(
                AnnotatedString(candidate),
                style = style,
                constraints = Constraints(maxWidth = maxWidth),
            )
            if (layout.size.height <= maxHeight) {
                best = mid
                lo = mid + 1
            } else {
                hi = mid - 1
            }
        }
        if (best <= start) best = start + 1
        pages += text.substring(start, best)
        start = best
    }
    return pages.ifEmpty { listOf("") }
}
